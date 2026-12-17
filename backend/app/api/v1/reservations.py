from __future__ import annotations

import uuid
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP
from typing import Any

from fastapi import APIRouter, Depends, Header, Request, Response
from sqlalchemy.dialects.postgresql import Range
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import CurrentUser, require_permission
from app.core.exceptions import (
    bad_request_error,
    business_rule_error,
    conflict_error,
    not_found_error,
)
from app.core.security import generate_booking_ref
from app.models.auth import Hotel
from app.models.base import ApprovalRequest
from app.models.billing import Payment
from app.models.guests_res import (
    Group,
    GroupBlock,
    Guest,
    Reservation,
    ReservationRoom,
    ReservationRoomNight,
    ReservationStatusHistory,
    RoomAssignment,
)
from app.models.rooms import (
    ExtraPersonRate,
    Policy,
    RatePlan,
    Room,
    RoomBlock,
    RoomRate,
    RoomType,
    RoomTypeInventory,
)
from app.services.common import (
    check_idempotency,
    next_document_number,
    post_journal_entry,
    record_audit_log,
    save_idempotency,
)
from app.services.engines import RateRule, calculate_stay_pricing, round_currency
from app.services.pdf_service import build_confirmation_pdf

router = APIRouter(tags=["reservations"])


class ReservationRoomInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    room_type_id: uuid.UUID
    rate_plan_id: uuid.UUID
    arrival: date
    departure: date
    adults: int = Field(default=2, ge=1)
    children: int = Field(default=0, ge=0)
    room_id: uuid.UUID | None = None


class DepositInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    method: str = "CASH"
    currency: str = Field(default="USD", min_length=3, max_length=3)
    amount: Decimal = Field(gt=0)
    reference: str | None = None


class ReservationCreateBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    primary_guest_id: uuid.UUID
    group_id: uuid.UUID | None = None
    company_id: uuid.UUID | None = None
    rooms: list[ReservationRoomInput] = Field(min_length=1)
    source: str = Field(default="PHONE", max_length=30)
    market_segment: str = Field(default="LEISURE", max_length=30)
    expected_arrival_time: str | None = None
    early_arrival_requested: bool = False
    late_departure_requested: bool = False
    is_tentative: bool = False
    option_expires_at: datetime | None = None
    is_complimentary: bool = False
    is_house_use: bool = False
    complimentary_reason: str | None = None
    special_requests: str | None = None
    discount_percent: Decimal = Field(default=Decimal("0.00"), ge=0, le=100)
    discount_reason: str | None = None
    deposit: DepositInput | None = None


class AssignRoomBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    reservation_room_id: uuid.UUID
    room_id: uuid.UUID


class CancelReservationBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    reason: str = Field(min_length=2)
    apply_fee: bool = False


class ModifyReservationBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    arrival: date | None = None
    departure: date | None = None
    adults: int | None = Field(default=None, ge=1)
    children: int | None = Field(default=None, ge=0)
    special_requests: str | None = None
    expected_arrival_time: str | None = None


class GroupCreateBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: str = Field(min_length=2, max_length=30)
    name: str = Field(min_length=2, max_length=200)
    contact_name: str | None = None
    contact_phone: str | None = None
    contact_email: str | None = None
    company_id: uuid.UUID | None = None
    billing_arrangement: str = Field(default="INDIVIDUAL", pattern="^(INDIVIDUAL|MASTER|SPLIT)$")
    release_date: date | None = None


async def _ensure_inventory_row_locked(
    db: AsyncSession,
    hotel_id: uuid.UUID,
    rt: RoomType,
    night: date,
) -> RoomTypeInventory:
    res = await db.execute(
        select(RoomTypeInventory)
        .where(RoomTypeInventory.room_type_id == rt.id, RoomTypeInventory.night == night)
        .with_for_update()
    )
    inv = res.scalar_one_or_none()
    if not inv:
        active_cnt = (
            await db.execute(
                select(func.count()).select_from(Room).where(
                    Room.hotel_id == hotel_id,
                    Room.room_type_id == rt.id,
                    Room.inventory_status != "INACTIVE",
                )
            )
        ).scalar_one()
        inv = RoomTypeInventory(
            room_type_id=rt.id,
            night=night,
            hotel_id=hotel_id,
            sellable=active_cnt,
            committed=0,
            overbook_limit=rt.overbook_limit,
        )
        db.add(inv)
        await db.flush()
    return inv


async def _price_line(
    db: AsyncSession,
    hotel_id: uuid.UUID,
    rt: RoomType,
    rate_plan_id: uuid.UUID,
    arrival: date,
    departure: date,
    adults: int,
    children: int,
    applied_discount_pct: Decimal,
    is_comp: bool,
) -> list[dict[str, Any]]:
    if is_comp:
        nights = []
        cur = arrival
        while cur < departure:
            nights.append({"night": cur, "rate_amount": Decimal("0.00"), "extra_person_amount": Decimal("0.00"), "discount_amount": Decimal("0.00"), "net_amount": Decimal("0.00")})
            cur += timedelta(days=1)
        return nights

    rate_rows = (
        await db.execute(
            select(RoomRate).where(
                RoomRate.hotel_id == hotel_id,
                RoomRate.rate_plan_id == rate_plan_id,
                RoomRate.room_type_id == rt.id,
                RoomRate.is_active.is_(True),
            )
        )
    ).scalars().all()
    ep = (
        await db.execute(
            select(ExtraPersonRate).where(
                ExtraPersonRate.rate_plan_id == rate_plan_id,
                ExtraPersonRate.room_type_id == rt.id,
            )
        )
    ).scalar_one_or_none()
    rules = [
        RateRule(r.rate_kind, r.amount, r.valid_from, r.valid_to, tuple(r.weekdays) if r.weekdays else None)
        for r in rate_rows
    ]
    priced = calculate_stay_pricing(
        arrival, departure, rules, adults, children, rt.base_occupancy,
        ep.adult_rate if ep else Decimal("0.00"),
        ep.child_rate if ep else Decimal("0.00"),
        applied_discount_pct,
    )
    return [
        {
            "night": n.night,
            "rate_amount": n.base_rate,
            "extra_person_amount": n.extra_person_amount,
            "discount_amount": n.discount_amount,
            "net_amount": n.net_amount,
        }
        for n in priced
    ]


@router.get("/reservations")
async def list_reservations(
    q: str | None = None,
    status: str | None = None,
    current: CurrentUser = Depends(require_permission("reservations", "view")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    stmt = (
        select(Reservation, Guest)
        .join(Guest, Reservation.primary_guest_id == Guest.id)
        .where(Reservation.hotel_id == current.hotel_id)
    )
    if status:
        stmt = stmt.where(Reservation.status == status)
    if q and q.strip():
        term = f"%{q.strip()}%"
        stmt = stmt.where(
            or_(
                Reservation.booking_ref.ilike(term),
                Guest.first_name.ilike(term),
                Guest.last_name.ilike(term),
                Guest.phone_e164.ilike(term),
                Guest.email.ilike(term),
            )
        )
    rows = (await db.execute(stmt.order_by(Reservation.created_at.desc()).limit(100))).all()
    rts = {rt.id: rt for rt in (await db.execute(select(RoomType).where(RoomType.hotel_id == current.hotel_id))).scalars().all()}
    rms = {r.id: r.room_number for r in (await db.execute(select(Room).where(Room.hotel_id == current.hotel_id))).scalars().all()}

    items = []
    for res, g in rows:
        assigns = (
            await db.execute(
                select(RoomAssignment).where(
                    RoomAssignment.reservation_room_id.in_([rr.id for rr in res.rooms]),
                    RoomAssignment.is_active.is_(True),
                )
            )
        ).scalars().all()
        assign_map = {a.reservation_room_id: a.room_id for a in assigns}
        items.append(
            {
                "id": str(res.id),
                "booking_ref": res.booking_ref,
                "status": res.status,
                "source": res.source,
                "market_segment": res.market_segment,
                "guest_id": str(g.id),
                "guest_name": f"{g.first_name} {g.last_name}",
                "guest_phone": g.phone_e164,
                "estimated_total": str(res.estimated_total),
                "discount_percent": str(res.discount_percent),
                "discount_status": res.discount_status,
                "is_complimentary": res.is_complimentary,
                "is_house_use": res.is_house_use,
                "created_at": res.created_at.isoformat(),
                "rooms": [
                    {
                        "id": str(rr.id),
                        "room_type_id": str(rr.room_type_id),
                        "room_type_name": rts[rr.room_type_id].name_en if rr.room_type_id in rts else "",
                        "rate_plan_id": str(rr.rate_plan_id),
                        "arrival": str(rr.arrival),
                        "departure": str(rr.departure),
                        "adults": rr.adults,
                        "children": rr.children,
                        "status": rr.status,
                        "room_id": str(assign_map[rr.id]) if rr.id in assign_map else None,
                        "room_number": rms.get(assign_map[rr.id]) if rr.id in assign_map else None,
                        "estimated_line_total": str(rr.estimated_line_total),
                    }
                    for rr in res.rooms
                ],
            }
        )
    return {"items": items}


@router.get("/reservations/calendar")
async def reservation_calendar(
    start: date,
    days: int = 14,
    current: CurrentUser = Depends(require_permission("reservations", "view")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    end = start + timedelta(days=days)
    rooms = (await db.execute(select(Room).where(Room.hotel_id == current.hotel_id, Room.inventory_status != "INACTIVE").order_by(Room.room_number))).scalars().all()
    rts = (await db.execute(select(RoomType).where(RoomType.hotel_id == current.hotel_id).order_by(RoomType.code))).scalars().all()
    lines = (
        await db.execute(
            select(ReservationRoom, Reservation, Guest)
            .join(Reservation, ReservationRoom.reservation_id == Reservation.id)
            .join(Guest, Reservation.primary_guest_id == Guest.id)
            .where(
                ReservationRoom.hotel_id == current.hotel_id,
                ReservationRoom.status.in_(["TENTATIVE", "CONFIRMED", "GUARANTEED", "CHECKED_IN"]),
                ReservationRoom.arrival < end,
                ReservationRoom.departure > start,
            )
        )
    ).all()
    assigns = (
        await db.execute(
            select(RoomAssignment).where(RoomAssignment.hotel_id == current.hotel_id, RoomAssignment.is_active.is_(True))
        )
    ).scalars().all()
    assign_by_rr = {a.reservation_room_id: str(a.room_id) for a in assigns}

    return {
        "start": str(start),
        "end": str(end),
        "room_types": [{"id": str(rt.id), "code": rt.code, "name_en": rt.name_en} for rt in rts],
        "rooms": [{"id": str(r.id), "room_number": r.room_number, "room_type_id": str(r.room_type_id), "inventory_status": r.inventory_status, "housekeeping_status": r.housekeeping_status} for r in rooms],
        "bars": [
            {
                "reservation_id": str(res.id),
                "reservation_room_id": str(rr.id),
                "booking_ref": res.booking_ref,
                "guest_name": f"{g.first_name} {g.last_name}",
                "status": rr.status,
                "room_type_id": str(rr.room_type_id),
                "room_id": assign_by_rr.get(rr.id),
                "arrival": str(rr.arrival),
                "departure": str(rr.departure),
            }
            for rr, res, g in lines
        ],
    }


@router.post("/reservations", status_code=201)
async def create_reservation(
    body: ReservationCreateBody,
    request: Request,
    response: Response,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    current: CurrentUser = Depends(require_permission("reservations", "create")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """
    Create reservation inside single ACID transaction with:
    - Idempotency-Key replay protection (FR-RES-017, AT-RES-05)
    - Deterministic row locking on room_type_inventory (BR-004, AT-RES-01)
    - GiST exclusion constraint on room_assignments (BR-003, AT-RES-02)
    - Discount limit & approval routing (BR-012, AT-RES-06)
    """
    payload_dict = body.model_dump(mode="json")
    replay = await check_idempotency(
        db, key=idempotency_key, method="POST", path="/api/v1/reservations", payload=payload_dict
    )
    if replay:
        response.status_code = replay[0]
        return replay[1]

    hotel = (await db.execute(select(Hotel).where(Hotel.id == current.hotel_id))).scalar_one()
    bdate = hotel.business_date

    # Validate dates & capacity (BR-002, BR-005)
    for line in body.rooms:
        if line.departure <= line.arrival:
            raise business_rule_error("BR-002", "Departure date must be later than arrival date.")
        if line.arrival < bdate:
            raise business_rule_error("BR-002", "Arrival date cannot be before current business date.")
        if (line.departure - line.arrival).days > 90:
            raise business_rule_error("BR-002", "Stay length exceeds 90-night maximum.")

    # Discount limit check (BR-012, AT-RES-06)
    role_disc_limit = current.limit_percent_for("reservations") or Decimal("0.00")
    discount_pending = False
    applied_disc_pct = body.discount_percent
    if body.discount_percent > Decimal("0.00"):
        if not body.discount_reason:
            raise business_rule_error("BR-012", "A reason is required when applying a discount.")
        if body.discount_percent > role_disc_limit:
            discount_pending = True
            applied_disc_pct = Decimal("0.00")  # Excluded from price until approved (AT-RES-06)

    # Lock room_type_inventory deterministically ordered by (room_type_id, night)
    lock_pairs: set[tuple[uuid.UUID, date]] = set()
    rt_cache: dict[uuid.UUID, RoomType] = {}
    for line in body.rooms:
        rt = (await db.execute(select(RoomType).where(RoomType.id == line.room_type_id, RoomType.hotel_id == current.hotel_id))).scalar_one_or_none()
        if not rt or not rt.is_active:
            raise not_found_error("Room type not found or inactive.")
        if line.adults > rt.max_adults or line.children > rt.max_children or (line.adults + line.children) > (rt.max_occupancy + rt.max_extra_beds):
            raise business_rule_error("BR-005", f"Occupancy exceeds room type {rt.code} limits.")
        rt_cache[rt.id] = rt
        if not body.is_tentative:
            cur = line.arrival
            while cur < line.departure:
                lock_pairs.add((rt.id, cur))
                cur += timedelta(days=1)

    for rt_id, night in sorted(lock_pairs, key=lambda x: (str(x[0]), x[1])):
        inv = await _ensure_inventory_row_locked(db, current.hotel_id, rt_cache[rt_id], night)
        needed = sum(1 for l in body.rooms if l.room_type_id == rt_id and l.arrival <= night < l.departure)
        if inv.committed + needed > inv.sellable + inv.overbook_limit:
            raise conflict_error(
                "NO_AVAILABILITY",
                f"Insufficient availability for {rt_cache[rt_id].name_en} on {night}.",
                extra={"room_type_id": str(rt_id), "night": str(night)},
            )
        inv.committed += needed

    # Snapshot cancellation policy from first rate plan
    rp = (await db.execute(select(RatePlan).where(RatePlan.id == body.rooms[0].rate_plan_id))).scalar_one_or_none()
    pol_snap: dict[str, Any] = {}
    if rp and rp.cancellation_policy_id:
        pol = (await db.execute(select(Policy).where(Policy.id == rp.cancellation_policy_id))).scalar_one_or_none()
        if pol:
            pol_snap = {"code": pol.code, "name": pol.name_en, "rules": pol.rules_json}

    init_status = "TENTATIVE" if body.is_tentative else ("GUARANTEED" if body.deposit else "CONFIRMED")
    booking_ref = generate_booking_ref(8)

    res = Reservation(
        hotel_id=current.hotel_id,
        booking_ref=booking_ref,
        primary_guest_id=body.primary_guest_id,
        group_id=body.group_id,
        company_id=body.company_id,
        status=init_status,
        is_complimentary=body.is_complimentary,
        is_house_use=body.is_house_use,
        complimentary_reason=body.complimentary_reason,
        source=body.source,
        market_segment=body.market_segment,
        expected_arrival_time=body.expected_arrival_time,
        early_arrival_requested=body.early_arrival_requested,
        late_departure_requested=body.late_departure_requested,
        option_expires_at=body.option_expires_at,
        cancellation_policy_snapshot=pol_snap,
        special_requests=body.special_requests,
        discount_percent=body.discount_percent,
        discount_status="PENDING" if discount_pending else ("APPLIED" if body.discount_percent > 0 else "NONE"),
        discount_reason=body.discount_reason,
        created_by=current.user.id,
    )
    db.add(res)
    await db.flush()

    total_est = Decimal("0.00")
    out_lines: list[dict[str, Any]] = []
    for line in body.rooms:
        rt = rt_cache[line.room_type_id]
        nights_data = await _price_line(
            db, current.hotel_id, rt, line.rate_plan_id, line.arrival, line.departure,
            line.adults, line.children, applied_disc_pct, body.is_complimentary or body.is_house_use,
        )
        line_total = sum((n["net_amount"] for n in nights_data), Decimal("0.00"))
        total_est += line_total

        rr = ReservationRoom(
            hotel_id=current.hotel_id,
            reservation_id=res.id,
            room_type_id=line.room_type_id,
            rate_plan_id=line.rate_plan_id,
            arrival=line.arrival,
            departure=line.departure,
            adults=line.adults,
            children=line.children,
            status=init_status,
            estimated_line_total=line_total,
            created_by=current.user.id,
        )
        db.add(rr)
        await db.flush()

        for n in nights_data:
            db.add(
                ReservationRoomNight(
                    reservation_room_id=rr.id,
                    night=n["night"],
                    rate_amount=n["rate_amount"],
                    extra_person_amount=n["extra_person_amount"],
                    discount_amount=n["discount_amount"],
                )
            )

        if line.room_id and not body.is_tentative:
            # Verify room not OOO in stay range
            rng = Range(line.arrival, line.departure, bounds="[)")
            ooo = (
                await db.execute(
                    select(RoomBlock).where(
                        RoomBlock.room_id == line.room_id,
                        RoomBlock.status == "ACTIVE",
                        RoomBlock.block_type.in_(["OOO", "HOLD", "HOUSE_USE"]),
                        RoomBlock.block_range.op("&&")(rng),
                    )
                )
            ).scalar_one_or_none()
            if ooo:
                raise conflict_error("ROOM_BLOCKED", "Selected room is blocked (OOO/Hold) during requested dates.")
            db.add(
                RoomAssignment(
                    hotel_id=current.hotel_id,
                    reservation_room_id=rr.id,
                    room_id=line.room_id,
                    stay_range=rng,
                    is_active=True,
                    assigned_by=current.user.id,
                )
            )
            try:
                await db.flush()
            except IntegrityError as exc:
                await db.rollback()
                raise conflict_error("ROOM_CONFLICT", "Selected room already has an overlapping assignment (BR-003).") from exc

        out_lines.append(
            {
                "id": str(rr.id),
                "room_type_id": str(rr.room_type_id),
                "arrival": str(rr.arrival),
                "departure": str(rr.departure),
                "estimated_line_total": str(line_total),
                "nights": [{"night": str(n["night"]), "rate": str(n["rate_amount"])} for n in nights_data],
            }
        )

    res.estimated_total = total_est

    if discount_pending:
        db.add(
            ApprovalRequest(
                hotel_id=current.hotel_id,
                approval_type="RESERVATION_DISCOUNT",
                entity_type="RESERVATION",
                entity_id=res.id,
                requested_by=current.user.id,
                percent=body.discount_percent,
                reason=body.discount_reason or "Discount exceeds role limit",
                status="PENDING",
            )
        )

    deposit_receipt_number = None
    if body.deposit:
        deposit_receipt_number = await next_document_number(db, current.hotel_id, "RCPT", bdate.year, "RCPT")
        pay = Payment(
            hotel_id=current.hotel_id,
            receipt_number=deposit_receipt_number,
            method=body.deposit.method,
            tendered_currency=body.deposit.currency.upper(),
            tendered_amount=body.deposit.amount,
            exchange_rate_value=Decimal("1.000000"),
            base_amount=body.deposit.amount,
            reference=body.deposit.reference,
            reservation_id=res.id,
            business_date=bdate,
            is_deposit=True,
            created_by=current.user.id,
        )
        db.add(pay)
        await db.flush()
        await post_journal_entry(
            db,
            hotel_id=current.hotel_id,
            business_date=bdate,
            source_type="DEPOSIT",
            source_id=pay.id,
            description=f"Reservation Deposit — {booking_ref}",
            lines=[
                ("1010", "Cash / Bank Clearing", pay.base_amount, Decimal("0.00"), deposit_receipt_number),
                ("2200", "Advance Guest Deposits", Decimal("0.00"), pay.base_amount, booking_ref),
            ],
        )

    db.add(
        ReservationStatusHistory(
            reservation_id=res.id,
            from_status=None,
            to_status=init_status,
            changed_by=current.user.id,
        )
    )
    await record_audit_log(
        db,
        hotel_id=current.hotel_id,
        actor_user_id=current.user.id,
        actor_username=current.user.username,
        action="RESERVATION_CREATED",
        entity_type="RESERVATION",
        entity_id=str(res.id),
        changes={"booking_ref": booking_ref, "status": init_status, "estimated_total": str(total_est)},
        request=request,
    )

    resp_body = {
        "id": str(res.id),
        "booking_ref": booking_ref,
        "status": init_status,
        "discount_status": res.discount_status,
        "estimated_total": str(total_est),
        "deposit_receipt_number": deposit_receipt_number,
        "rooms": out_lines,
    }
    await save_idempotency(
        db,
        hotel_id=current.hotel_id,
        user_id=current.user.id,
        key=idempotency_key,
        method="POST",
        path="/api/v1/reservations",
        payload=payload_dict,
        status_code=201,
        response_body=resp_body,
    )
    await db.commit()
    return resp_body


@router.post("/reservations/{reservation_id}/assign-room")
async def assign_room(
    reservation_id: uuid.UUID,
    body: AssignRoomBody,
    request: Request,
    current: CurrentUser = Depends(require_permission("reservations", "edit")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    rr = (
        await db.execute(
            select(ReservationRoom).where(
                ReservationRoom.id == body.reservation_room_id,
                ReservationRoom.reservation_id == reservation_id,
                ReservationRoom.hotel_id == current.hotel_id,
            )
        )
    ).scalar_one_or_none()
    if not rr:
        raise not_found_error("Reservation room line not found.")

    room = (await db.execute(select(Room).where(Room.id == body.room_id, Room.hotel_id == current.hotel_id))).scalar_one_or_none()
    if not room:
        raise not_found_error("Room not found.")

    rng = Range(rr.arrival, rr.departure, bounds="[)")
    ooo = (
        await db.execute(
            select(RoomBlock).where(
                RoomBlock.room_id == room.id,
                RoomBlock.status == "ACTIVE",
                RoomBlock.block_type.in_(["OOO", "HOLD", "HOUSE_USE"]),
                RoomBlock.block_range.op("&&")(rng),
            )
        )
    ).scalar_one_or_none()
    if ooo:
        raise conflict_error("ROOM_BLOCKED", f"Room {room.room_number} is blocked ({ooo.block_type}) during stay dates.")

    # Deactivate existing assignment if reassigning
    prev = (
        await db.execute(
            select(RoomAssignment).where(RoomAssignment.reservation_room_id == rr.id, RoomAssignment.is_active.is_(True))
        )
    ).scalars().all()
    for p in prev:
        p.is_active = False
    await db.flush()

    db.add(
        RoomAssignment(
            hotel_id=current.hotel_id,
            reservation_room_id=rr.id,
            room_id=room.id,
            stay_range=rng,
            is_active=True,
            assigned_by=current.user.id,
        )
    )
    try:
        await db.flush()
    except IntegrityError as exc:
        await db.rollback()
        raise conflict_error("ROOM_CONFLICT", f"Room {room.room_number} is already assigned for overlapping nights (BR-003).") from exc

    await record_audit_log(
        db, hotel_id=current.hotel_id, actor_user_id=current.user.id, actor_username=current.user.username,
        action="ROOM_ASSIGNED", entity_type="RESERVATION", entity_id=str(reservation_id),
        changes={"room_number": room.room_number}, request=request,
    )
    await db.commit()
    return {"ok": True, "room_number": room.room_number}


@router.patch("/reservations/{reservation_id}")
async def modify_reservation(
    reservation_id: uuid.UUID,
    body: ModifyReservationBody,
    request: Request,
    current: CurrentUser = Depends(require_permission("reservations", "edit")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Modify reservation with BR-006 state protection."""
    res = (await db.execute(select(Reservation).where(Reservation.id == reservation_id, Reservation.hotel_id == current.hotel_id))).scalar_one_or_none()
    if not res:
        raise not_found_error("Reservation not found.")
    if res.status in ("CHECKED_OUT", "CANCELLED", "NO_SHOW"):
        raise business_rule_error("BR-006", f"Cannot modify reservation in status {res.status}.")

    if body.special_requests is not None:
        res.special_requests = body.special_requests
    if body.expected_arrival_time is not None:
        res.expected_arrival_time = body.expected_arrival_time

    if body.arrival or body.departure:
        rr = res.rooms[0]
        if res.status == "CHECKED_IN" and body.arrival and body.arrival != rr.arrival:
            raise business_rule_error("BR-006", "Checked-in reservations cannot change arrival date.")
        new_arr = body.arrival or rr.arrival
        new_dep = body.departure or rr.departure
        if new_dep <= new_arr:
            raise business_rule_error("BR-002", "Departure must be after arrival.")
        rr.arrival = new_arr
        rr.departure = new_dep
        # Update active assignment range if exists
        assign = (await db.execute(select(RoomAssignment).where(RoomAssignment.reservation_room_id == rr.id, RoomAssignment.is_active.is_(True)))).scalar_one_or_none()
        if assign:
            assign.stay_range = Range(new_arr, new_dep, bounds="[)")
            try:
                await db.flush()
            except IntegrityError as exc:
                await db.rollback()
                raise conflict_error("ROOM_CONFLICT", "Room not available for modified dates.") from exc

    db.add(
        ReservationStatusHistory(
            reservation_id=res.id,
            from_status=res.status,
            to_status=res.status,
            changes_json=body.model_dump(mode="json", exclude_none=True),
            changed_by=current.user.id,
        )
    )
    await record_audit_log(
        db, hotel_id=current.hotel_id, actor_user_id=current.user.id, actor_username=current.user.username,
        action="RESERVATION_MODIFIED", entity_type="RESERVATION", entity_id=str(res.id), request=request,
    )
    await db.commit()
    return {"ok": True}


@router.post("/reservations/{reservation_id}/cancel")
async def cancel_reservation(
    reservation_id: uuid.UUID,
    body: CancelReservationBody,
    request: Request,
    current: CurrentUser = Depends(require_permission("reservations", "void")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Cancel reservation, release inventory & active room assignment, and compute policy fee (BR-007, AT-RES-07)."""
    res = (await db.execute(select(Reservation).where(Reservation.id == reservation_id, Reservation.hotel_id == current.hotel_id))).scalar_one_or_none()
    if not res:
        raise not_found_error("Reservation not found.")
    if res.status in ("CHECKED_IN", "CHECKED_OUT", "CANCELLED", "NO_SHOW"):
        raise business_rule_error("BR-007", f"Reservation in status {res.status} cannot be cancelled.")

    hotel = (await db.execute(select(Hotel).where(Hotel.id == current.hotel_id))).scalar_one()
    old_status = res.status

    # Calculate cancellation fee from attached snapshot
    rules = (res.cancellation_policy_snapshot or {}).get("rules", {})
    free_days = int(rules.get("free_days_before", 7))
    fee_pct = Decimal(str(rules.get("late_fee_percent", 50)))
    first_arrival = min(rr.arrival for rr in res.rooms)
    days_before = (first_arrival - hotel.business_date).days
    calculated_fee = Decimal("0.00")
    if days_before < free_days:
        calculated_fee = round_currency(res.estimated_total * (fee_pct / Decimal("100")), "USD")

    # Release inventory if it was holding inventory
    if old_status != "TENTATIVE":
        for rr in res.rooms:
            cur = rr.arrival
            while cur < rr.departure:
                inv = (
                    await db.execute(
                        select(RoomTypeInventory)
                        .where(RoomTypeInventory.room_type_id == rr.room_type_id, RoomTypeInventory.night == cur)
                        .with_for_update()
                    )
                ).scalar_one_or_none()
                if inv and inv.committed > 0:
                    inv.committed -= 1
                cur += timedelta(days=1)

            assigns = (
                await db.execute(
                    select(RoomAssignment).where(RoomAssignment.reservation_room_id == rr.id, RoomAssignment.is_active.is_(True))
                )
            ).scalars().all()
            for a in assigns:
                a.is_active = False
            rr.status = "CANCELLED"

    res.status = "CANCELLED"
    res.cancel_reason = body.reason
    res.cancelled_at = datetime.now(timezone.utc)
    res.cancelled_by = current.user.id
    res.cancellation_fee = calculated_fee if (body.apply_fee and current.can("reservations", "approve")) else Decimal("0.00")

    db.add(
        ReservationStatusHistory(
            reservation_id=res.id,
            from_status=old_status,
            to_status="CANCELLED",
            reason=body.reason,
            changed_by=current.user.id,
        )
    )
    await record_audit_log(
        db, hotel_id=current.hotel_id, actor_user_id=current.user.id, actor_username=current.user.username,
        action="RESERVATION_CANCELLED", entity_type="RESERVATION", entity_id=str(res.id),
        changes={"calculated_fee": str(calculated_fee), "applied_fee": str(res.cancellation_fee)},
        reason=body.reason, request=request,
    )
    await db.commit()
    return {
        "ok": True,
        "status": "CANCELLED",
        "calculated_fee": str(calculated_fee),
        "applied_fee": str(res.cancellation_fee),
    }


@router.get("/reservations/{reservation_id}/confirmation.pdf")
async def download_confirmation_pdf(
    reservation_id: uuid.UUID,
    lang: str = "en",
    current: CurrentUser = Depends(require_permission("reservations", "view")),
    db: AsyncSession = Depends(get_db),
) -> Response:
    res = (await db.execute(select(Reservation).where(Reservation.id == reservation_id, Reservation.hotel_id == current.hotel_id))).scalar_one_or_none()
    if not res:
        raise not_found_error("Reservation not found.")
    hotel = (await db.execute(select(Hotel).where(Hotel.id == current.hotel_id))).scalar_one()
    guest = (await db.execute(select(Guest).where(Guest.id == res.primary_guest_id))).scalar_one()
    rts = {rt.id: rt.name_en for rt in (await db.execute(select(RoomType).where(RoomType.hotel_id == current.hotel_id))).scalars().all()}
    rps = {rp.id: rp.name_en for rp in (await db.execute(select(RatePlan).where(RatePlan.hotel_id == current.hotel_id))).scalars().all()}

    pdf_bytes = build_confirmation_pdf(
        {"name_en": hotel.name_en, "name_km": hotel.name_km, "phone": hotel.phone, "check_in_time": hotel.check_in_time, "check_out_time": hotel.check_out_time},
        {"booking_ref": res.booking_ref, "status": res.status, "estimated_total": str(res.estimated_total)},
        {"first_name": guest.first_name, "last_name": guest.last_name, "phone_e164": guest.phone_e164, "email": guest.email},
        [
            {
                "room_type_name": rts.get(rr.room_type_id, ""),
                "rate_plan_name": rps.get(rr.rate_plan_id, ""),
                "arrival": str(rr.arrival),
                "departure": str(rr.departure),
                "adults": rr.adults,
                "children": rr.children,
                "estimated_line_total": str(rr.estimated_line_total),
            }
            for rr in res.rooms
        ],
        lang=lang,
    )
    return Response(content=pdf_bytes, media_type="application/pdf", headers={"Content-Disposition": f'inline; filename="confirmation-{res.booking_ref}.pdf"'})


@router.get("/groups")
async def list_groups(
    current: CurrentUser = Depends(require_permission("reservations", "view")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    rows = (await db.execute(select(Group).where(Group.hotel_id == current.hotel_id).order_by(Group.created_at.desc()))).scalars().all()
    return {
        "items": [
            {
                "id": str(g.id),
                "code": g.code,
                "name": g.name,
                "contact_name": g.contact_name,
                "contact_phone": g.contact_phone,
                "billing_arrangement": g.billing_arrangement,
                "release_date": str(g.release_date) if g.release_date else None,
                "status": g.status,
            }
            for g in rows
        ]
    }


@router.post("/groups", status_code=201)
async def create_group(
    body: GroupCreateBody,
    current: CurrentUser = Depends(require_permission("reservations", "create")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    grp = Group(
        hotel_id=current.hotel_id,
        code=body.code.upper(),
        name=body.name,
        contact_name=body.contact_name,
        contact_phone=body.contact_phone,
        contact_email=body.contact_email,
        company_id=body.company_id,
        billing_arrangement=body.billing_arrangement,
        release_date=body.release_date,
    )
    db.add(grp)
    await db.commit()
    return {"id": str(grp.id), "code": grp.code}
