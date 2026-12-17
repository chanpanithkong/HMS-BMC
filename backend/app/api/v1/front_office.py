from __future__ import annotations

import uuid
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP
from typing import Any

from fastapi import APIRouter, Depends, Header, Request, Response
from sqlalchemy.dialects.postgresql import Range
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import CurrentUser, require_permission
from app.core.exceptions import business_rule_error, conflict_error, not_found_error
from app.core.security import generate_booking_ref
from app.models.auth import Hotel
from app.models.base import HotelSetting
from app.models.billing import (
    ArAccount,
    ChargeTax,
    Folio,
    FolioCharge,
    Payment,
    PaymentAllocation,
    Refund,
    TaxDefinition,
)
from app.models.guests_res import (
    CheckIn,
    CheckOut,
    Guest,
    Reservation,
    ReservationRoom,
    ReservationRoomNight,
    ReservationStatusHistory,
    RoomAssignment,
    RoomMove,
)
from app.models.operations import HousekeepingTask, RoomStatusLog
from app.models.rooms import ExtraPersonRate, Room, RoomBlock, RoomRate, RoomType, RoomTypeInventory
from app.services.common import (
    check_idempotency,
    next_document_number,
    post_journal_entry,
    record_audit_log,
    save_idempotency,
)
from app.services.engines import (
    RateRule,
    TaxSpec,
    calculate_line_taxes,
    calculate_stay_pricing,
    compute_folio_balance,
    round_currency,
)
from app.services.pdf_service import build_registration_card_pdf

router = APIRouter(tags=["front_office"])


class CheckInBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    reservation_room_id: uuid.UUID
    room_id: uuid.UUID
    early_checkin_waive: bool = False
    deposit_override_reason: str | None = None


class WalkInBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    guest_id: uuid.UUID
    room_type_id: uuid.UUID
    rate_plan_id: uuid.UUID
    room_id: uuid.UUID
    departure: date
    adults: int = Field(default=2, ge=1)
    children: int = Field(default=0, ge=0)
    special_requests: str | None = None


class CheckOutBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    reservation_room_id: uuid.UUID
    late_checkout_waive: bool = False
    late_checkout_force_fee: bool = False
    ar_company_id: uuid.UUID | None = None


class RoomMoveBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    reservation_room_id: uuid.UUID
    to_room_id: uuid.UUID
    reason: str = Field(min_length=2)


async def _is_inspection_mandatory(db: AsyncSession, hotel_id: uuid.UUID) -> bool:
    s = (
        await db.execute(
            select(HotelSetting).where(
                HotelSetting.hotel_id == hotel_id,
                HotelSetting.setting_group == "general",
                HotelSetting.setting_key == "operations",
                HotelSetting.is_active.is_(True),
            )
        )
    ).scalar_one_or_none()
    if s and isinstance(s.value_json, dict):
        return bool(s.value_json.get("inspection_mandatory", True))
    return True


async def _validate_eligible_room_for_checkin(
    db: AsyncSession, hotel_id: uuid.UUID, room: Room, rr: ReservationRoom
) -> None:
    if room.inventory_status in ("OOO", "INACTIVE"):
        raise business_rule_error("BR-026", f"Room {room.room_number} is {room.inventory_status} and not sellable.", "ROOM_NOT_ELIGIBLE")
    if room.occupancy_status == "OCCUPIED":
        raise conflict_error("ROOM_OCCUPIED", f"Room {room.room_number} is currently occupied.")
    mandatory_insp = await _is_inspection_mandatory(db, hotel_id)
    allowed_hk = {"INSPECTED"} if mandatory_insp else {"CLEAN", "INSPECTED"}
    if room.housekeeping_status not in allowed_hk:
        # Suggest eligible clean rooms of same type (AT-FO-01)
        sug_rows = (
            await db.execute(
                select(Room).where(
                    Room.hotel_id == hotel_id,
                    Room.room_type_id == rr.room_type_id,
                    Room.inventory_status.in_(["ACTIVE", "OOS"]),
                    Room.occupancy_status == "VACANT",
                    Room.housekeeping_status.in_(list(allowed_hk)),
                )
            )
        ).scalars().all()
        raise conflict_error(
            "ROOM_NOT_READY",
            f"Room not ready (housekeeping status: {room.housekeeping_status}).",
            extra={"suggested_rooms": [{"id": str(r.id), "room_number": r.room_number} for r in sug_rows]},
        )


async def _get_folio_balance(db: AsyncSession, folio: Folio) -> Decimal:
    net_chg = sum((c.net_amount for c in folio.charges if c.status == "POSTED"), Decimal("0.00"))
    tax_chg = sum((c.tax_amount for c in folio.charges if c.status == "POSTED"), Decimal("0.00"))
    alloc = Decimal(
        (await db.execute(select(func.coalesce(func.sum(PaymentAllocation.amount), 0)).where(PaymentAllocation.folio_id == folio.id))).scalar_one()
    )
    refs = Decimal(
        (await db.execute(select(func.coalesce(func.sum(Refund.amount), 0)).where(Refund.folio_id == folio.id, Refund.status == "COMPLETED"))).scalar_one()
    )
    return compute_folio_balance(net_chg, tax_chg, alloc, refs)


async def _post_room_night_charge(
    db: AsyncSession,
    hotel: Hotel,
    folio: Folio,
    rr: ReservationRoom,
    room: Room,
    night_row: ReservationRoomNight,
) -> FolioCharge:
    tax_defs = (
        await db.execute(
            select(TaxDefinition).where(TaxDefinition.hotel_id == hotel.id, TaxDefinition.is_active.is_(True))
        )
    ).scalars().all()
    specs = [
        TaxSpec(t.code, t.name_en, t.rate, t.is_inclusive, tuple(t.applies_to), t.calc_order, tuple(t.compound_on), t.effective_from, t.effective_to, t.version)
        for t in tax_defs
    ]
    net_room = round_currency(night_row.rate_amount + night_row.extra_person_amount - night_row.discount_amount, hotel.base_currency)
    taxes = calculate_line_taxes(net_room, "ROOM", night_row.night, specs, hotel.base_currency)
    tax_tot = sum((t.tax_amount for t in taxes if not t.is_inclusive), Decimal("0.00"))
    gross_tot = net_room + tax_tot

    chg = FolioCharge(
        hotel_id=hotel.id,
        folio_id=folio.id,
        charge_code="ROOM",
        category="ROOM",
        description=f"Room {room.room_number} Nightly Charge ({night_row.night})",
        business_date=hotel.business_date,
        quantity=Decimal("1.000"),
        unit_price=night_row.rate_amount + night_row.extra_person_amount,
        discount_amount=night_row.discount_amount,
        net_amount=net_room,
        tax_amount=tax_tot,
        gross_amount=gross_tot,
        source_type="NIGHT_AUDIT",
        source_id=rr.id,
    )
    db.add(chg)
    await db.flush()
    for tx in taxes:
        td = next(t for t in tax_defs if t.code == tx.tax_code)
        db.add(
            ChargeTax(
                charge_id=chg.id,
                tax_definition_id=td.id,
                tax_code=tx.tax_code,
                tax_name=tx.tax_name,
                rate=tx.rate,
                definition_version=tx.definition_version,
                is_inclusive=tx.is_inclusive,
                base_amount=tx.base_amount,
                tax_amount=tx.tax_amount,
            )
        )
    night_row.posted_charge_id = chg.id

    if gross_tot > 0:
        je_lines = [
            ("1100", "Guest Ledger Receivable", gross_tot, Decimal("0.00"), chg.description),
            ("4000", "Room Revenue", Decimal("0.00"), net_room, chg.description),
        ]
        for tx in taxes:
            if tx.tax_amount > 0:
                je_lines.append(("2110", tx.tax_name, Decimal("0.00"), tx.tax_amount, tx.tax_code))
        await post_journal_entry(
            db,
            hotel_id=hotel.id,
            business_date=hotel.business_date,
            source_type="FOLIO_CHARGE",
            source_id=chg.id,
            description=chg.description,
            lines=je_lines,
        )
    return chg


@router.get("/check-ins/arrivals")
async def list_arrivals(
    target_date: date | None = None,
    current: CurrentUser = Depends(require_permission("front_office", "view")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    hotel = (await db.execute(select(Hotel).where(Hotel.id == current.hotel_id))).scalar_one()
    d = target_date or hotel.business_date
    rows = (
        await db.execute(
            select(ReservationRoom, Reservation, Guest, RoomType)
            .join(Reservation, ReservationRoom.reservation_id == Reservation.id)
            .join(Guest, Reservation.primary_guest_id == Guest.id)
            .join(RoomType, ReservationRoom.room_type_id == RoomType.id)
            .where(
                ReservationRoom.hotel_id == current.hotel_id,
                ReservationRoom.arrival == d,
                ReservationRoom.status.in_(["CONFIRMED", "GUARANTEED", "CHECKED_IN"]),
            )
        )
    ).all()
    assigns = {
        a.reservation_room_id: a.room_id
        for a in (await db.execute(select(RoomAssignment).where(RoomAssignment.hotel_id == current.hotel_id, RoomAssignment.is_active.is_(True)))).scalars().all()
    }
    rooms = {r.id: r for r in (await db.execute(select(Room).where(Room.hotel_id == current.hotel_id))).scalars().all()}

    return {
        "business_date": str(d),
        "items": [
            {
                "reservation_id": str(res.id),
                "reservation_room_id": str(rr.id),
                "booking_ref": res.booking_ref,
                "guest_id": str(g.id),
                "guest_name": f"{g.first_name} {g.last_name}",
                "guest_has_id": len([gi for gi in g.identifications if gi.is_active]) > 0,
                "room_type_id": str(rt.id),
                "room_type_name": rt.name_en,
                "arrival": str(rr.arrival),
                "departure": str(rr.departure),
                "adults": rr.adults,
                "children": rr.children,
                "status": rr.status,
                "assigned_room_id": str(assigns[rr.id]) if rr.id in assigns else None,
                "assigned_room_number": rooms[assigns[rr.id]].room_number if rr.id in assigns and assigns[rr.id] in rooms else None,
                "assigned_room_hk": rooms[assigns[rr.id]].housekeeping_status if rr.id in assigns and assigns[rr.id] in rooms else None,
                "special_requests": res.special_requests,
            }
            for rr, res, g, rt in rows
        ],
    }


@router.get("/check-outs/departures")
async def list_departures(
    target_date: date | None = None,
    current: CurrentUser = Depends(require_permission("front_office", "view")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    hotel = (await db.execute(select(Hotel).where(Hotel.id == current.hotel_id))).scalar_one()
    d = target_date or hotel.business_date
    rows = (
        await db.execute(
            select(ReservationRoom, Reservation, Guest, RoomType)
            .join(Reservation, ReservationRoom.reservation_id == Reservation.id)
            .join(Guest, Reservation.primary_guest_id == Guest.id)
            .join(RoomType, ReservationRoom.room_type_id == RoomType.id)
            .where(
                ReservationRoom.hotel_id == current.hotel_id,
                ReservationRoom.status.in_(["CHECKED_IN", "CHECKED_OUT"]),
            )
            .order_by(ReservationRoom.departure)
        )
    ).all()
    assigns = {
        a.reservation_room_id: a.room_id
        for a in (await db.execute(select(RoomAssignment).where(RoomAssignment.hotel_id == current.hotel_id, RoomAssignment.is_active.is_(True)))).scalars().all()
    }
    rooms = {r.id: r for r in (await db.execute(select(Room).where(Room.hotel_id == current.hotel_id))).scalars().all()}
    folios = {
        f.reservation_room_id: f
        for f in (await db.execute(select(Folio).where(Folio.hotel_id == current.hotel_id))).scalars().all()
        if f.reservation_room_id
    }

    items = []
    for rr, res, g, rt in rows:
        f = folios.get(rr.id)
        bal = await _get_folio_balance(db, f) if f else Decimal("0.00")
        items.append(
            {
                "reservation_id": str(res.id),
                "reservation_room_id": str(rr.id),
                "booking_ref": res.booking_ref,
                "guest_name": f"{g.first_name} {g.last_name}",
                "room_type_name": rt.name_en,
                "room_id": str(assigns[rr.id]) if rr.id in assigns else None,
                "room_number": rooms[assigns[rr.id]].room_number if rr.id in assigns and assigns[rr.id] in rooms else None,
                "arrival": str(rr.arrival),
                "departure": str(rr.departure),
                "is_due_today": rr.departure == d,
                "status": rr.status,
                "late_departure_requested": res.late_departure_requested,
                "folio_id": str(f.id) if f else None,
                "folio_number": f.folio_number if f else None,
                "folio_balance": f"{bal:.2f}",
            }
        )
    return {"business_date": str(d), "items": items}


@router.post("/check-ins", status_code=201)
async def check_in_guest(
    body: CheckInBody,
    request: Request,
    response: Response,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    current: CurrentUser = Depends(require_permission("front_office", "create")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """
    Atomic check-in (BR-026, AT-FO-01..03, FR-FO-008..010):
    - Verify Confirmed/Guaranteed & arrival == business_date
    - Verify eligible room (Active, Vacant, Clean/Inspected per D-14, no conflict)
    - Set room OCCUPIED, reservation CHECKED_IN, create Folio, transfer deposits in ONE transaction.
    """
    payload_dict = body.model_dump(mode="json")
    replay = await check_idempotency(
        db, key=idempotency_key, method="POST", path="/api/v1/check-ins", payload=payload_dict
    )
    if replay:
        response.status_code = replay[0]
        return replay[1]

    hotel = (await db.execute(select(Hotel).where(Hotel.id == current.hotel_id))).scalar_one()
    rr = (
        await db.execute(
            select(ReservationRoom)
            .where(ReservationRoom.id == body.reservation_room_id, ReservationRoom.hotel_id == current.hotel_id)
            .with_for_update()
        )
    ).scalar_one_or_none()
    if not rr:
        raise not_found_error("Reservation room line not found.")

    res = (await db.execute(select(Reservation).where(Reservation.id == rr.reservation_id).with_for_update())).scalar_one()
    if rr.status not in ("CONFIRMED", "GUARANTEED"):
        raise business_rule_error("BR-026", f"Cannot check in reservation in status {rr.status}.")
    if rr.arrival > hotel.business_date:
        raise business_rule_error("BR-026", "Cannot check in future arrival before business date.")

    room = (
        await db.execute(select(Room).where(Room.id == body.room_id, Room.hotel_id == current.hotel_id).with_for_update())
    ).scalar_one_or_none()
    if not room:
        raise not_found_error("Room not found.")

    await _validate_eligible_room_for_checkin(db, current.hotel_id, room, rr)

    # Ensure active assignment points to this room
    existing_assigns = (
        await db.execute(select(RoomAssignment).where(RoomAssignment.reservation_room_id == rr.id, RoomAssignment.is_active.is_(True)))
    ).scalars().all()
    if not any(a.room_id == room.id for a in existing_assigns):
        for a in existing_assigns:
            a.is_active = False
        await db.flush()
        db.add(
            RoomAssignment(
                hotel_id=current.hotel_id,
                reservation_room_id=rr.id,
                room_id=room.id,
                stay_range=Range(rr.arrival, rr.departure, bounds="[)"),
                is_active=True,
                assigned_by=current.user.id,
            )
        )
        try:
            await db.flush()
        except IntegrityError as exc:
            await db.rollback()
            raise conflict_error("ROOM_CONFLICT", "Room has conflicting assignment.") from exc

    # Update statuses atomically (BR-028)
    room.occupancy_status = "OCCUPIED"
    rr.status = "CHECKED_IN"
    res.status = "CHECKED_IN"

    db.add(
        RoomStatusLog(
            hotel_id=current.hotel_id,
            room_id=room.id,
            dimension="OCCUPANCY",
            from_value="VACANT",
            to_value="OCCUPIED",
            changed_by=current.user.id,
        )
    )
    ci = CheckIn(
        hotel_id=current.hotel_id,
        reservation_room_id=rr.id,
        room_id=room.id,
        checked_in_by=current.user.id,
        early_checkin_waived=body.early_checkin_waive,
        deposit_override_reason=body.deposit_override_reason,
    )
    db.add(ci)

    # Create Guest Folio & transfer reservation deposits (FR-FO-010, FR-BILL-006)
    folio_num = await next_document_number(db, current.hotel_id, "FOL", hotel.business_date.year, "FOL")
    folio = Folio(
        hotel_id=current.hotel_id,
        folio_number=folio_num,
        folio_type="GUEST",
        reservation_id=res.id,
        reservation_room_id=rr.id,
        guest_id=res.primary_guest_id,
        company_id=res.company_id,
        currency=hotel.base_currency,
        status="OPEN",
        created_by=current.user.id,
    )
    db.add(folio)
    await db.flush()

    deposits = (
        await db.execute(
            select(Payment).where(
                Payment.reservation_id == res.id,
                Payment.folio_id.is_(None),
                Payment.status == "POSTED",
            )
        )
    ).scalars().all()
    transferred = Decimal("0.00")
    for dep in deposits:
        dep.folio_id = folio.id
        db.add(PaymentAllocation(payment_id=dep.id, folio_id=folio.id, amount=dep.base_amount))
        transferred += dep.base_amount

    db.add(
        ReservationStatusHistory(
            reservation_id=res.id,
            from_status="CONFIRMED",
            to_status="CHECKED_IN",
            changed_by=current.user.id,
        )
    )
    await record_audit_log(
        db,
        hotel_id=current.hotel_id,
        actor_user_id=current.user.id,
        actor_username=current.user.username,
        action="GUEST_CHECKED_IN",
        entity_type="CHECK_IN",
        entity_id=str(ci.id),
        changes={"booking_ref": res.booking_ref, "room_number": room.room_number, "folio_number": folio_num, "deposit_transferred": str(transferred)},
        request=request,
    )

    resp_body = {
        "check_in_id": str(ci.id),
        "folio_id": str(folio.id),
        "folio_number": folio_num,
        "room_number": room.room_number,
        "deposit_transferred": str(transferred),
        "status": "CHECKED_IN",
    }
    await save_idempotency(
        db, hotel_id=current.hotel_id, user_id=current.user.id,
        key=idempotency_key, method="POST", path="/api/v1/check-ins",
        payload=payload_dict, status_code=201, response_body=resp_body,
    )
    await db.commit()
    return resp_body


@router.post("/walk-ins", status_code=201)
async def walk_in_check_in(
    body: WalkInBody,
    request: Request,
    current: CurrentUser = Depends(require_permission("front_office", "create")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """One-step walk-in reservation + check-in on current business date (FR-FO-006, UC-04)."""
    hotel = (await db.execute(select(Hotel).where(Hotel.id == current.hotel_id))).scalar_one()
    bdate = hotel.business_date
    if body.departure <= bdate:
        raise business_rule_error("BR-002", "Departure date must be after today.")

    rt = (await db.execute(select(RoomType).where(RoomType.id == body.room_type_id, RoomType.hotel_id == current.hotel_id))).scalar_one_or_none()
    room = (await db.execute(select(Room).where(Room.id == body.room_id, Room.hotel_id == current.hotel_id).with_for_update())).scalar_one_or_none()
    if not rt or not room:
        raise not_found_error("Room type or room not found.")

    # Check room readiness
    mandatory_insp = await _is_inspection_mandatory(db, current.hotel_id)
    allowed_hk = {"INSPECTED"} if mandatory_insp else {"CLEAN", "INSPECTED"}
    if room.occupancy_status != "VACANT" or room.housekeeping_status not in allowed_hk or room.inventory_status not in ("ACTIVE", "OOS"):
        raise conflict_error("ROOM_NOT_ELIGIBLE", f"Room {room.room_number} is not eligible for immediate walk-in.")

    # Lock inventory
    cur = bdate
    while cur < body.departure:
        inv = (
            await db.execute(
                select(RoomTypeInventory).where(RoomTypeInventory.room_type_id == rt.id, RoomTypeInventory.night == cur).with_for_update()
            )
        ).scalar_one_or_none()
        if inv:
            if inv.committed + 1 > inv.sellable + inv.overbook_limit:
                raise conflict_error("NO_AVAILABILITY", f"No availability for {rt.name_en} on {cur}.")
            inv.committed += 1
        cur += timedelta(days=1)

    rate_rows = (await db.execute(select(RoomRate).where(RoomRate.rate_plan_id == body.rate_plan_id, RoomRate.room_type_id == rt.id, RoomRate.is_active.is_(True)))).scalars().all()
    rules = [RateRule(r.rate_kind, r.amount, r.valid_from, r.valid_to, tuple(r.weekdays) if r.weekdays else None) for r in rate_rows]
    priced = calculate_stay_pricing(bdate, body.departure, rules, body.adults, body.children, rt.base_occupancy)
    est_tot = sum((n.net_amount for n in priced), Decimal("0.00"))

    res = Reservation(
        hotel_id=current.hotel_id,
        booking_ref=generate_booking_ref(8),
        primary_guest_id=body.guest_id,
        status="CHECKED_IN",
        source="WALK_IN",
        market_segment="WALK_IN",
        special_requests=body.special_requests,
        estimated_total=est_tot,
        created_by=current.user.id,
    )
    db.add(res)
    await db.flush()
    rr = ReservationRoom(
        hotel_id=current.hotel_id,
        reservation_id=res.id,
        room_type_id=rt.id,
        rate_plan_id=body.rate_plan_id,
        arrival=bdate,
        departure=body.departure,
        adults=body.adults,
        children=body.children,
        status="CHECKED_IN",
        estimated_line_total=est_tot,
    )
    db.add(rr)
    await db.flush()
    for n in priced:
        db.add(ReservationRoomNight(reservation_room_id=rr.id, night=n.night, rate_amount=n.base_rate, extra_person_amount=n.extra_person_amount))

    db.add(RoomAssignment(hotel_id=current.hotel_id, reservation_room_id=rr.id, room_id=room.id, stay_range=Range(bdate, body.departure, bounds="[)"), is_active=True, assigned_by=current.user.id))
    room.occupancy_status = "OCCUPIED"
    ci = CheckIn(hotel_id=current.hotel_id, reservation_room_id=rr.id, room_id=room.id, checked_in_by=current.user.id)
    db.add(ci)

    folio_num = await next_document_number(db, current.hotel_id, "FOL", bdate.year, "FOL")
    folio = Folio(hotel_id=current.hotel_id, folio_number=folio_num, folio_type="GUEST", reservation_id=res.id, reservation_room_id=rr.id, guest_id=body.guest_id, currency=hotel.base_currency, status="OPEN")
    db.add(folio)
    await db.flush()

    await record_audit_log(
        db, hotel_id=current.hotel_id, actor_user_id=current.user.id, actor_username=current.user.username,
        action="WALKIN_CHECKED_IN", entity_type="RESERVATION", entity_id=str(res.id),
        changes={"booking_ref": res.booking_ref, "room_number": room.room_number, "folio_number": folio_num}, request=request,
    )
    await db.commit()
    return {"reservation_id": str(res.id), "booking_ref": res.booking_ref, "folio_id": str(folio.id), "folio_number": folio_num, "room_number": room.room_number}


@router.post("/room-moves")
async def move_room(
    body: RoomMoveBody,
    request: Request,
    current: CurrentUser = Depends(require_permission("front_office", "edit")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """In-house room move setting previous room Vacant-Dirty and creating departure cleaning task (BR-032)."""
    hotel = (await db.execute(select(Hotel).where(Hotel.id == current.hotel_id))).scalar_one()
    rr = (await db.execute(select(ReservationRoom).where(ReservationRoom.id == body.reservation_room_id, ReservationRoom.hotel_id == current.hotel_id))).scalar_one_or_none()
    if not rr or rr.status != "CHECKED_IN":
        raise business_rule_error("BR-032", "Room move is only permitted for checked-in stays.")

    old_assign = (await db.execute(select(RoomAssignment).where(RoomAssignment.reservation_room_id == rr.id, RoomAssignment.is_active.is_(True)))).scalar_one()
    from_room = (await db.execute(select(Room).where(Room.id == old_assign.room_id).with_for_update())).scalar_one()
    to_room = (await db.execute(select(Room).where(Room.id == body.to_room_id, Room.hotel_id == current.hotel_id).with_for_update())).scalar_one_or_none()
    if not to_room:
        raise not_found_error("Target room not found.")

    await _validate_eligible_room_for_checkin(db, current.hotel_id, to_room, rr)

    old_assign.is_active = False
    await db.flush()
    db.add(
        RoomAssignment(
            hotel_id=current.hotel_id,
            reservation_room_id=rr.id,
            room_id=to_room.id,
            stay_range=Range(hotel.business_date, rr.departure, bounds="[)"),
            is_active=True,
            assigned_by=current.user.id,
        )
    )
    from_room.occupancy_status = "VACANT"
    from_room.housekeeping_status = "DIRTY"
    to_room.occupancy_status = "OCCUPIED"

    db.add(RoomMove(hotel_id=current.hotel_id, reservation_room_id=rr.id, from_room_id=from_room.id, to_room_id=to_room.id, reason=body.reason, moved_by=current.user.id))
    db.add(HousekeepingTask(hotel_id=current.hotel_id, room_id=from_room.id, task_type="DEPARTURE", priority="HIGH", business_date=hotel.business_date, status="PENDING", notes=f"Room move from {from_room.room_number} to {to_room.room_number}"))

    await record_audit_log(
        db, hotel_id=current.hotel_id, actor_user_id=current.user.id, actor_username=current.user.username,
        action="ROOM_MOVED", entity_type="ROOM_MOVE", entity_id=str(rr.id),
        changes={"from": from_room.room_number, "to": to_room.room_number}, reason=body.reason, request=request,
    )
    await db.commit()
    return {"ok": True, "from_room": from_room.room_number, "to_room": to_room.room_number}


@router.post("/check-outs")
async def check_out_guest(
    body: CheckOutBody,
    request: Request,
    response: Response,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    current: CurrentUser = Depends(require_permission("front_office", "create")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """
    Atomic check-out (BR-027, AT-FO-04..06):
    - Post any unposted room nights up to business_date
    - Apply late check-out fee if applicable & not waived
    - Block if folio balance != 0 unless AR transfer approved
    - Set reservation CHECKED_OUT, room VACANT + DIRTY, create DEPARTURE HK task
    """
    payload_dict = body.model_dump(mode="json")
    replay = await check_idempotency(
        db, key=idempotency_key, method="POST", path="/api/v1/check-outs", payload=payload_dict
    )
    if replay:
        response.status_code = replay[0]
        return replay[1]

    hotel = (await db.execute(select(Hotel).where(Hotel.id == current.hotel_id))).scalar_one()
    rr = (await db.execute(select(ReservationRoom).where(ReservationRoom.id == body.reservation_room_id, ReservationRoom.hotel_id == current.hotel_id).with_for_update())).scalar_one_or_none()
    if not rr or rr.status != "CHECKED_IN":
        raise business_rule_error("BR-027", "Only checked-in stays can be checked out.")

    res = (await db.execute(select(Reservation).where(Reservation.id == rr.reservation_id).with_for_update())).scalar_one()
    assign = (await db.execute(select(RoomAssignment).where(RoomAssignment.reservation_room_id == rr.id, RoomAssignment.is_active.is_(True)))).scalar_one()
    room = (await db.execute(select(Room).where(Room.id == assign.room_id).with_for_update())).scalar_one()
    folio = (await db.execute(select(Folio).where(Folio.reservation_room_id == rr.id).with_for_update())).scalar_one()

    # Post any unposted room nights up to business_date (FR-FO-015)
    unposted = (
        await db.execute(
            select(ReservationRoomNight)
            .where(
                ReservationRoomNight.reservation_room_id == rr.id,
                ReservationRoomNight.night < rr.departure,
                ReservationRoomNight.night <= hotel.business_date,
                ReservationRoomNight.posted_charge_id.is_(None),
            )
            .order_by(ReservationRoomNight.night)
        )
    ).scalars().all()
    for nr in unposted:
        # Only post nights < departure (excluding departure night itself if departing today)
        if nr.night < hotel.business_date or nr.night == rr.arrival:
            await _post_room_night_charge(db, hotel, folio, rr, room, nr)

    # Late check-out fee check (FR-FO-014, AT-FO-06)
    late_fee = Decimal("0.00")
    now_local = datetime.now(timezone(timedelta(hours=7)))
    cutoff_hour, cutoff_min = map(int, hotel.check_out_time.split(":"))
    if (body.late_checkout_force_fee or now_local.hour > cutoff_hour + 2) and not body.late_checkout_waive:
        # 50% of first nightly rate
        first_night = rr.nights[0].rate_amount if rr.nights else Decimal("0.00")
        late_fee = (first_night * Decimal("0.50")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        if late_fee > 0:
            db.add(
                FolioCharge(
                    hotel_id=hotel.id,
                    folio_id=folio.id,
                    charge_code="LATE_CO",
                    category="FEE",
                    description=f"Late Check-out Fee (Room {room.room_number})",
                    business_date=hotel.business_date,
                    quantity=Decimal("1.000"),
                    unit_price=late_fee,
                    discount_amount=Decimal("0.00"),
                    net_amount=late_fee,
                    tax_amount=Decimal("0.00"),
                    gross_amount=late_fee,
                )
            )
            await db.flush()

    await db.refresh(folio)
    balance = await _get_folio_balance(db, folio)

    if balance != Decimal("0.00"):
        if body.ar_company_id and current.can("front_office", "approve"):
            ar = (await db.execute(select(ArAccount).where(ArAccount.company_id == body.ar_company_id))).scalar_one_or_none()
            if not ar:
                ar = ArAccount(hotel_id=hotel.id, company_id=body.ar_company_id, account_number=f"AR-{str(body.ar_company_id)[:6].upper()}")
                db.add(ar)
                await db.flush()
            folio.ar_account_id = ar.id
            folio.company_id = body.ar_company_id
            folio.status = "TRANSFERRED_AR"
        else:
            raise business_rule_error(
                "BR-027",
                f"Check-out blocked: folio balance is {balance:.2f} USD. Settle balance or transfer to approved AR account.",
                "FOLIO_BALANCE_NONZERO",
                extra={"balance": f"{balance:.2f}"},
            )
    else:
        folio.status = "CLOSED"

    is_early_dep = hotel.business_date < rr.departure
    if is_early_dep:
        # Release remaining nights inventory
        cur = hotel.business_date
        while cur < rr.departure:
            inv = (
                await db.execute(
                    select(RoomTypeInventory).where(RoomTypeInventory.room_type_id == rr.room_type_id, RoomTypeInventory.night == cur).with_for_update()
                )
            ).scalar_one_or_none()
            if inv and inv.committed > 0:
                inv.committed -= 1
            cur += timedelta(days=1)

    assign.is_active = False
    room.occupancy_status = "VACANT"
    room.housekeeping_status = "DIRTY"
    rr.status = "CHECKED_OUT"
    if all(r.status == "CHECKED_OUT" for r in res.rooms):
        res.status = "CHECKED_OUT"

    co = CheckOut(
        hotel_id=hotel.id,
        reservation_room_id=rr.id,
        room_id=room.id,
        checked_out_by=current.user.id,
        late_checkout_fee=late_fee,
        late_checkout_waived=body.late_checkout_waive,
        is_early_departure=is_early_dep,
    )
    db.add(co)
    db.add(RoomStatusLog(hotel_id=hotel.id, room_id=room.id, dimension="OCCUPANCY", from_value="OCCUPIED", to_value="VACANT", changed_by=current.user.id))
    db.add(RoomStatusLog(hotel_id=hotel.id, room_id=room.id, dimension="HOUSEKEEPING", from_value="CLEAN", to_value="DIRTY", reason="Check-out", changed_by=current.user.id))

    hk_task = HousekeepingTask(
        hotel_id=hotel.id,
        room_id=room.id,
        task_type="DEPARTURE",
        priority="HIGH",
        business_date=hotel.business_date,
        status="PENDING",
        notes=f"Departure clean after check-out ({res.booking_ref})",
    )
    db.add(hk_task)

    await record_audit_log(
        db, hotel_id=hotel.id, actor_user_id=current.user.id, actor_username=current.user.username,
        action="GUEST_CHECKED_OUT", entity_type="CHECK_OUT", entity_id=str(co.id),
        changes={"booking_ref": res.booking_ref, "room_number": room.room_number, "late_fee": str(late_fee)}, request=request,
    )

    resp_body = {
        "check_out_id": str(co.id),
        "room_number": room.room_number,
        "room_housekeeping_status": "DIRTY",
        "housekeeping_task_id": str(hk_task.id),
        "status": "CHECKED_OUT",
    }
    await save_idempotency(
        db, hotel_id=hotel.hotel_id if hasattr(hotel, "hotel_id") else current.hotel_id, user_id=current.user.id,
        key=idempotency_key, method="POST", path="/api/v1/check-outs",
        payload=payload_dict, status_code=200, response_body=resp_body,
    )
    await db.commit()
    return resp_body


@router.get("/front-office/registration-card/{reservation_room_id}.pdf")
async def download_registration_card(
    reservation_room_id: uuid.UUID,
    lang: str = "en",
    current: CurrentUser = Depends(require_permission("front_office", "view")),
    db: AsyncSession = Depends(get_db),
) -> Response:
    rr = (await db.execute(select(ReservationRoom).where(ReservationRoom.id == reservation_room_id, ReservationRoom.hotel_id == current.hotel_id))).scalar_one_or_none()
    if not rr:
        raise not_found_error("Stay not found.")
    res = (await db.execute(select(Reservation).where(Reservation.id == rr.reservation_id))).scalar_one()
    guest = (await db.execute(select(Guest).where(Guest.id == res.primary_guest_id))).scalar_one()
    hotel = (await db.execute(select(Hotel).where(Hotel.id == current.hotel_id))).scalar_one()
    assign = (await db.execute(select(RoomAssignment).where(RoomAssignment.reservation_room_id == rr.id, RoomAssignment.is_active.is_(True)))).scalar_one_or_none()
    room_num = ""
    if assign:
        rm = (await db.execute(select(Room).where(Room.id == assign.room_id))).scalar_one_or_none()
        room_num = rm.room_number if rm else ""

    pdf = build_registration_card_pdf(
        {"name_en": hotel.name_en},
        {"first_name": guest.first_name, "last_name": guest.last_name, "nationality": guest.nationality, "phone_e164": guest.phone_e164, "email": guest.email},
        {"booking_ref": res.booking_ref, "room_number": room_num, "arrival": str(rr.arrival), "departure": str(rr.departure)},
        lang=lang,
    )
    return Response(content=pdf, media_type="application/pdf", headers={"Content-Disposition": f'inline; filename="regcard-{res.booking_ref}.pdf"'})
