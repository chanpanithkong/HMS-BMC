from __future__ import annotations

import uuid
from datetime import date, timedelta
from decimal import Decimal
from typing import Any

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.dialects.postgresql import Range
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import CurrentUser, require_permission
from app.core.exceptions import business_rule_error, conflict_error, not_found_error
from app.models.auth import Hotel
from app.models.guests_res import Reservation, ReservationRoom, RoomAssignment
from app.models.operations import HousekeepingTask, MaintenanceWorkOrder, RoomStatusLog
from app.models.rooms import (
    Amenity,
    Building,
    ExtraPersonRate,
    Floor,
    Policy,
    RatePlan,
    Room,
    RoomBlock,
    RoomRate,
    RoomType,
    RoomTypeBed,
    RoomTypeInventory,
)
from app.services.common import record_audit_log
from app.services.engines import RateRule, calculate_stay_pricing

router = APIRouter(tags=["rooms_and_rates"])


class BuildingCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: str = Field(min_length=1, max_length=20)
    name_en: str = Field(min_length=1, max_length=120)
    name_km: str | None = None


class FloorCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    building_id: uuid.UUID
    floor_number: int
    name_en: str = Field(min_length=1, max_length=120)
    name_km: str | None = None


class RoomTypeCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: str = Field(min_length=2, max_length=20)
    name_en: str = Field(min_length=2, max_length=120)
    name_km: str | None = None
    category: str = "STANDARD"
    description_en: str | None = None
    description_km: str | None = None
    base_occupancy: int = Field(default=2, ge=1)
    max_adults: int = Field(default=2, ge=1)
    max_children: int = Field(default=1, ge=0)
    max_occupancy: int = Field(default=3, ge=1)
    max_extra_beds: int = Field(default=1, ge=0)
    overbook_limit: int = Field(default=0, ge=0)
    beds: list[dict[str, Any]] = Field(default_factory=list)


class RoomCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    room_number: str = Field(min_length=1, max_length=16)
    room_type_id: uuid.UUID
    floor_id: uuid.UUID
    features: dict[str, Any] = Field(default_factory=dict)
    notes: str | None = None


class RoomUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    room_type_id: uuid.UUID | None = None
    floor_id: uuid.UUID | None = None
    inventory_status: str | None = Field(default=None, pattern="^(ACTIVE|OOS|OOO|INACTIVE)$")
    housekeeping_status: str | None = Field(default=None, pattern="^(DIRTY|CLEANING|CLEAN|INSPECTED)$")
    features: dict[str, Any] | None = None
    notes: str | None = None


class RatePlanCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: str = Field(min_length=2, max_length=30)
    name_en: str = Field(min_length=2, max_length=120)
    name_km: str | None = None
    currency: str = Field(default="USD", min_length=3, max_length=3)
    meal_plan: str = "ROOM_ONLY"
    cancellation_policy_id: uuid.UUID | None = None
    deposit_policy_id: uuid.UUID | None = None
    is_public: bool = True


class RoomRateCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    rate_plan_id: uuid.UUID
    room_type_id: uuid.UUID
    rate_kind: str = Field(pattern="^(STANDARD|WEEKEND|SEASON|SPECIAL_DATE)$")
    valid_from: date | None = None
    valid_to: date | None = None
    weekdays: list[int] | None = None
    amount: Decimal = Field(ge=0)
    label: str | None = None


class RoomBlockCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    room_id: uuid.UUID
    block_type: str = Field(pattern="^(OOO|OOS|HOLD|HOUSE_USE)$")
    start_date: date
    end_date: date
    reason: str = Field(min_length=2)
    work_order_id: uuid.UUID | None = None


@router.get("/buildings")
async def list_buildings(
    current: CurrentUser = Depends(require_permission("rooms", "view")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    rows = (await db.execute(select(Building).where(Building.hotel_id == current.hotel_id).order_by(Building.code))).scalars().all()
    floors = (await db.execute(select(Floor).where(Floor.hotel_id == current.hotel_id).order_by(Floor.floor_number))).scalars().all()
    return {
        "buildings": [{"id": str(b.id), "code": b.code, "name_en": b.name_en, "name_km": b.name_km} for b in rows],
        "floors": [{"id": str(f.id), "building_id": str(f.building_id), "floor_number": f.floor_number, "name_en": f.name_en, "name_km": f.name_km} for f in floors],
    }


@router.post("/buildings", status_code=201)
async def create_building(
    body: BuildingCreate,
    current: CurrentUser = Depends(require_permission("rooms", "create")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    b = Building(hotel_id=current.hotel_id, code=body.code.upper(), name_en=body.name_en, name_km=body.name_km)
    db.add(b)
    await db.commit()
    return {"id": str(b.id), "code": b.code}


@router.post("/floors", status_code=201)
async def create_floor(
    body: FloorCreate,
    current: CurrentUser = Depends(require_permission("rooms", "create")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    f = Floor(hotel_id=current.hotel_id, building_id=body.building_id, floor_number=body.floor_number, name_en=body.name_en, name_km=body.name_km)
    db.add(f)
    await db.commit()
    return {"id": str(f.id)}


@router.get("/amenities")
async def list_amenities(
    current: CurrentUser = Depends(require_permission("rooms", "view")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    rows = (await db.execute(select(Amenity).where(Amenity.hotel_id == current.hotel_id))).scalars().all()
    return {"items": [{"id": str(a.id), "code": a.code, "name_en": a.name_en, "name_km": a.name_km} for a in rows]}


@router.get("/room-types")
async def list_room_types(
    current: CurrentUser = Depends(require_permission("rooms", "view")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    rts = (await db.execute(select(RoomType).where(RoomType.hotel_id == current.hotel_id).order_by(RoomType.code))).scalars().all()
    return {
        "items": [
            {
                "id": str(rt.id),
                "code": rt.code,
                "name_en": rt.name_en,
                "name_km": rt.name_km,
                "category": rt.category,
                "description_en": rt.description_en,
                "description_km": rt.description_km,
                "base_occupancy": rt.base_occupancy,
                "max_adults": rt.max_adults,
                "max_children": rt.max_children,
                "max_occupancy": rt.max_occupancy,
                "max_extra_beds": rt.max_extra_beds,
                "overbook_limit": rt.overbook_limit,
                "is_active": rt.is_active,
                "beds": [{"bed_type": b.bed_type, "quantity": b.quantity} for b in rt.beds],
            }
            for rt in rts
        ]
    }


@router.post("/room-types", status_code=201)
async def create_room_type(
    body: RoomTypeCreate,
    request: Request,
    current: CurrentUser = Depends(require_permission("rooms", "create")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    if body.max_occupancy < body.max_adults:
        raise business_rule_error("BR-005", "max_occupancy must be >= max_adults.")
    rt = RoomType(
        hotel_id=current.hotel_id,
        code=body.code.upper(),
        name_en=body.name_en,
        name_km=body.name_km,
        category=body.category,
        description_en=body.description_en,
        description_km=body.description_km,
        base_occupancy=body.base_occupancy,
        max_adults=body.max_adults,
        max_children=body.max_children,
        max_occupancy=body.max_occupancy,
        max_extra_beds=body.max_extra_beds,
        overbook_limit=body.overbook_limit,
    )
    db.add(rt)
    await db.flush()
    for b in body.beds:
        db.add(RoomTypeBed(room_type_id=rt.id, bed_type=str(b.get("bed_type", "Queen")), quantity=int(b.get("quantity", 1))))
    await record_audit_log(
        db, hotel_id=current.hotel_id, actor_user_id=current.user.id, actor_username=current.user.username,
        action="ROOM_TYPE_CREATED", entity_type="ROOM_TYPE", entity_id=str(rt.id), changes={"code": rt.code}, request=request,
    )
    await db.commit()
    return {"id": str(rt.id), "code": rt.code}


@router.get("/rooms")
async def list_rooms(
    room_type_id: uuid.UUID | None = None,
    floor_id: uuid.UUID | None = None,
    inventory_status: str | None = None,
    housekeeping_status: str | None = None,
    occupancy_status: str | None = None,
    search: str | None = None,
    current: CurrentUser = Depends(require_permission("rooms", "view")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    q = select(Room).where(Room.hotel_id == current.hotel_id)
    if room_type_id:
        q = q.where(Room.room_type_id == room_type_id)
    if floor_id:
        q = q.where(Room.floor_id == floor_id)
    if inventory_status:
        q = q.where(Room.inventory_status == inventory_status)
    if housekeeping_status:
        q = q.where(Room.housekeeping_status == housekeeping_status)
    if occupancy_status:
        q = q.where(Room.occupancy_status == occupancy_status)
    if search:
        q = q.where(Room.room_number.ilike(f"%{search.strip()}%"))

    rooms = (await db.execute(q.order_by(Room.room_number))).scalars().all()
    rts = {rt.id: rt for rt in (await db.execute(select(RoomType).where(RoomType.hotel_id == current.hotel_id))).scalars().all()}
    floors = {fl.id: fl for fl in (await db.execute(select(Floor).where(Floor.hotel_id == current.hotel_id))).scalars().all()}

    return {
        "items": [
            {
                "id": str(r.id),
                "room_number": r.room_number,
                "room_type_id": str(r.room_type_id),
                "room_type_code": rts[r.room_type_id].code if r.room_type_id in rts else "",
                "room_type_name_en": rts[r.room_type_id].name_en if r.room_type_id in rts else "",
                "room_type_name_km": rts[r.room_type_id].name_km if r.room_type_id in rts else "",
                "floor_id": str(r.floor_id),
                "floor_name_en": floors[r.floor_id].name_en if r.floor_id in floors else "",
                "inventory_status": r.inventory_status,
                "housekeeping_status": r.housekeeping_status,
                "occupancy_status": r.occupancy_status,
                "dnd_flag": r.dnd_flag,
                "refused_service_flag": r.refused_service_flag,
                "features": r.features,
                "notes": r.notes,
            }
            for r in rooms
        ]
    }


@router.post("/rooms", status_code=201)
async def create_room(
    body: RoomCreate,
    request: Request,
    current: CurrentUser = Depends(require_permission("rooms", "create")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Create room with unique room number check (BR-001, AT-ROOM-01) and update inventory."""
    dup = (
        await db.execute(
            select(Room).where(Room.hotel_id == current.hotel_id, Room.room_number == body.room_number.strip())
        )
    ).scalar_one_or_none()
    if dup:
        raise conflict_error("ROOM_NUMBER_EXISTS", "Room number already exists in this property.")

    room = Room(
        hotel_id=current.hotel_id,
        room_number=body.room_number.strip(),
        room_type_id=body.room_type_id,
        floor_id=body.floor_id,
        inventory_status="ACTIVE",
        housekeeping_status="DIRTY",
        occupancy_status="VACANT",
        features=body.features,
        notes=body.notes,
        created_by=current.user.id,
    )
    db.add(room)
    await db.flush()

    # Increment sellable inventory for existing future nights of this room type (UC-02)
    hotel = (await db.execute(select(Hotel).where(Hotel.id == current.hotel_id))).scalar_one()
    inv_rows = (
        await db.execute(
            select(RoomTypeInventory).where(
                RoomTypeInventory.room_type_id == body.room_type_id,
                RoomTypeInventory.night >= hotel.business_date,
            )
        )
    ).scalars().all()
    for inv in inv_rows:
        inv.sellable += 1

    await record_audit_log(
        db, hotel_id=current.hotel_id, actor_user_id=current.user.id, actor_username=current.user.username,
        action="ROOM_CREATED", entity_type="ROOM", entity_id=str(room.id),
        changes={"room_number": room.room_number}, request=request,
    )
    await db.commit()
    return {"id": str(room.id), "room_number": room.room_number}


@router.patch("/rooms/{room_id}")
async def update_room(
    room_id: uuid.UUID,
    body: RoomUpdate,
    request: Request,
    current: CurrentUser = Depends(require_permission("rooms", "edit")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    room = (await db.execute(select(Room).where(Room.id == room_id, Room.hotel_id == current.hotel_id))).scalar_one_or_none()
    if not room:
        raise not_found_error("Room not found.")

    if body.housekeeping_status and body.housekeeping_status != room.housekeeping_status:
        db.add(
            RoomStatusLog(
                hotel_id=current.hotel_id,
                room_id=room.id,
                dimension="HOUSEKEEPING",
                from_value=room.housekeeping_status,
                to_value=body.housekeeping_status,
                changed_by=current.user.id,
            )
        )
        room.housekeeping_status = body.housekeeping_status

    if body.inventory_status and body.inventory_status != room.inventory_status:
        db.add(
            RoomStatusLog(
                hotel_id=current.hotel_id,
                room_id=room.id,
                dimension="INVENTORY",
                from_value=room.inventory_status,
                to_value=body.inventory_status,
                changed_by=current.user.id,
            )
        )
        room.inventory_status = body.inventory_status

    if body.room_type_id is not None:
        room.room_type_id = body.room_type_id
    if body.floor_id is not None:
        room.floor_id = body.floor_id
    if body.features is not None:
        room.features = body.features
    if body.notes is not None:
        room.notes = body.notes
    room.updated_by = current.user.id

    await record_audit_log(
        db, hotel_id=current.hotel_id, actor_user_id=current.user.id, actor_username=current.user.username,
        action="ROOM_UPDATED", entity_type="ROOM", entity_id=str(room.id), request=request,
    )
    await db.commit()
    return {"ok": True}


@router.post("/rooms/{room_id}/deactivate")
async def deactivate_room(
    room_id: uuid.UUID,
    request: Request,
    current: CurrentUser = Depends(require_permission("rooms", "void")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Prevent deactivation if future assignments exist (FR-ROOM-021)."""
    room = (await db.execute(select(Room).where(Room.id == room_id, Room.hotel_id == current.hotel_id))).scalar_one_or_none()
    if not room:
        raise not_found_error("Room not found.")
    hotel = (await db.execute(select(Hotel).where(Hotel.id == current.hotel_id))).scalar_one()
    conflicts = (
        await db.execute(
            select(Reservation.booking_ref, ReservationRoom.arrival, ReservationRoom.departure)
            .join(ReservationRoom, RoomAssignment.reservation_room_id == ReservationRoom.id)
            .join(Reservation, ReservationRoom.reservation_id == Reservation.id)
            .where(
                RoomAssignment.room_id == room.id,
                RoomAssignment.is_active.is_(True),
                ReservationRoom.departure > hotel.business_date,
                ReservationRoom.status.in_(["CONFIRMED", "GUARANTEED", "CHECKED_IN"]),
            )
        )
    ).all()
    if conflicts:
        raise conflict_error(
            "ROOM_HAS_FUTURE_RESERVATIONS",
            "Cannot deactivate room with active or future reservations.",
            extra={"affected_reservations": [{"booking_ref": b, "arrival": str(a), "departure": str(d)} for b, a, d in conflicts]},
        )
    room.inventory_status = "INACTIVE"
    await record_audit_log(
        db, hotel_id=current.hotel_id, actor_user_id=current.user.id, actor_username=current.user.username,
        action="ROOM_DEACTIVATED", entity_type="ROOM", entity_id=str(room.id), request=request,
    )
    await db.commit()
    return {"ok": True}


@router.get("/rooms/{room_id}/history")
async def get_room_history(
    room_id: uuid.UUID,
    current: CurrentUser = Depends(require_permission("rooms", "view")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    logs = (await db.execute(select(RoomStatusLog).where(RoomStatusLog.room_id == room_id).order_by(RoomStatusLog.changed_at.desc()).limit(50))).scalars().all()
    hk = (await db.execute(select(HousekeepingTask).where(HousekeepingTask.room_id == room_id).order_by(HousekeepingTask.business_date.desc()).limit(30))).scalars().all()
    wo = (await db.execute(select(MaintenanceWorkOrder).where(MaintenanceWorkOrder.room_id == room_id).order_by(MaintenanceWorkOrder.created_at.desc()).limit(30))).scalars().all()
    return {
        "status_logs": [{"dimension": l.dimension, "from": l.from_value, "to": l.to_value, "at": l.changed_at.isoformat()} for l in logs],
        "housekeeping_tasks": [{"id": str(t.id), "type": t.task_type, "status": t.status, "date": str(t.business_date)} for t in hk],
        "work_orders": [{"id": str(w.id), "number": w.work_order_number, "title": w.title, "status": w.status, "priority": w.priority} for w in wo],
    }


@router.get("/rate-plans")
async def list_rate_plans(
    current: CurrentUser = Depends(require_permission("rates", "view")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    plans = (await db.execute(select(RatePlan).where(RatePlan.hotel_id == current.hotel_id).order_by(RatePlan.code))).scalars().all()
    policies = (await db.execute(select(Policy).where(Policy.hotel_id == current.hotel_id))).scalars().all()
    return {
        "items": [
            {
                "id": str(p.id),
                "code": p.code,
                "name_en": p.name_en,
                "name_km": p.name_km,
                "currency": p.currency,
                "meal_plan": p.meal_plan,
                "is_public": p.is_public,
                "is_active": p.is_active,
            }
            for p in plans
        ],
        "policies": [{"id": str(pol.id), "type": pol.policy_type, "code": pol.code, "name_en": pol.name_en, "rules": pol.rules_json} for pol in policies],
    }


@router.post("/rate-plans", status_code=201)
async def create_rate_plan(
    body: RatePlanCreate,
    current: CurrentUser = Depends(require_permission("rates", "create")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    rp = RatePlan(
        hotel_id=current.hotel_id,
        code=body.code.upper(),
        name_en=body.name_en,
        name_km=body.name_km,
        currency=body.currency.upper(),
        meal_plan=body.meal_plan,
        cancellation_policy_id=body.cancellation_policy_id,
        deposit_policy_id=body.deposit_policy_id,
        is_public=body.is_public,
    )
    db.add(rp)
    await db.commit()
    return {"id": str(rp.id), "code": rp.code}


@router.get("/room-rates")
async def list_room_rates(
    current: CurrentUser = Depends(require_permission("rates", "view")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    rows = (await db.execute(select(RoomRate).where(RoomRate.hotel_id == current.hotel_id, RoomRate.is_active.is_(True)))).scalars().all()
    return {
        "items": [
            {
                "id": str(r.id),
                "rate_plan_id": str(r.rate_plan_id),
                "room_type_id": str(r.room_type_id),
                "rate_kind": r.rate_kind,
                "valid_from": str(r.valid_from) if r.valid_from else None,
                "valid_to": str(r.valid_to) if r.valid_to else None,
                "weekdays": r.weekdays,
                "amount": str(r.amount),
                "label": r.label,
            }
            for r in rows
        ]
    }


@router.post("/room-rates", status_code=201)
async def create_room_rate(
    body: RoomRateCreate,
    request: Request,
    current: CurrentUser = Depends(require_permission("rates", "create")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Store rate rule and reject overlapping seasonal/special-date ranges (BR-011, AT-ROOM-03)."""
    valid_range = None
    if body.rate_kind in ("SEASON", "SPECIAL_DATE"):
        if not body.valid_from or not body.valid_to or body.valid_to <= body.valid_from:
            raise business_rule_error("BR-011", "SEASON and SPECIAL_DATE rates require valid_to > valid_from.")
        valid_range = Range(body.valid_from, body.valid_to, bounds="[)")

    rr = RoomRate(
        hotel_id=current.hotel_id,
        rate_plan_id=body.rate_plan_id,
        room_type_id=body.room_type_id,
        rate_kind=body.rate_kind,
        valid_from=body.valid_from,
        valid_to=body.valid_to,
        valid_range=valid_range,
        weekdays=body.weekdays,
        amount=body.amount,
        label=body.label,
    )
    db.add(rr)
    try:
        await db.flush()
    except IntegrityError as exc:
        await db.rollback()
        raise conflict_error(
            "RATE_PERIOD_OVERLAP",
            f"Overlapping {body.rate_kind} period exists for this rate plan and room type (BR-011).",
        ) from exc

    await record_audit_log(
        db, hotel_id=current.hotel_id, actor_user_id=current.user.id, actor_username=current.user.username,
        action="ROOM_RATE_CREATED", entity_type="ROOM_RATE", entity_id=str(rr.id),
        changes={"rate_kind": body.rate_kind, "amount": str(body.amount)}, request=request,
    )
    await db.commit()
    return {"id": str(rr.id)}


@router.get("/room-rates/quote")
async def quote_room_rate(
    room_type_id: uuid.UUID,
    rate_plan_id: uuid.UUID,
    arrival: date,
    departure: date,
    adults: int = Query(default=2, ge=1),
    children: int = Query(default=0, ge=0),
    current: CurrentUser = Depends(require_permission("rates", "view")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    rt = (await db.execute(select(RoomType).where(RoomType.id == room_type_id, RoomType.hotel_id == current.hotel_id))).scalar_one_or_none()
    if not rt:
        raise not_found_error("Room type not found.")
    rate_rows = (
        await db.execute(
            select(RoomRate).where(
                RoomRate.hotel_id == current.hotel_id,
                RoomRate.rate_plan_id == rate_plan_id,
                RoomRate.room_type_id == room_type_id,
                RoomRate.is_active.is_(True),
            )
        )
    ).scalars().all()
    ep = (
        await db.execute(
            select(ExtraPersonRate).where(
                ExtraPersonRate.rate_plan_id == rate_plan_id,
                ExtraPersonRate.room_type_id == room_type_id,
            )
        )
    ).scalar_one_or_none()
    rules = [
        RateRule(
            rate_kind=r.rate_kind,
            amount=r.amount,
            valid_from=r.valid_from,
            valid_to=r.valid_to,
            weekdays=tuple(r.weekdays) if r.weekdays else None,
        )
        for r in rate_rows
    ]
    nights = calculate_stay_pricing(
        arrival, departure, rules, adults, children, rt.base_occupancy,
        ep.adult_rate if ep else Decimal("0.00"),
        ep.child_rate if ep else Decimal("0.00"),
    )
    return {
        "nights": [
            {
                "night": str(n.night),
                "rate_kind": n.rate_kind,
                "base_rate": str(n.base_rate),
                "extra_person_amount": str(n.extra_person_amount),
                "net_amount": str(n.net_amount),
            }
            for n in nights
        ],
        "estimated_total": str(sum((n.net_amount for n in nights), Decimal("0.00"))),
    }


@router.get("/room-blocks")
async def list_room_blocks(
    current: CurrentUser = Depends(require_permission("rooms", "view")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    rows = (
        await db.execute(
            select(RoomBlock, Room)
            .join(Room, RoomBlock.room_id == Room.id)
            .where(RoomBlock.hotel_id == current.hotel_id)
            .order_by(RoomBlock.start_date.desc())
        )
    ).all()
    return {
        "items": [
            {
                "id": str(b.id),
                "room_id": str(b.room_id),
                "room_number": rm.room_number,
                "block_type": b.block_type,
                "start_date": str(b.start_date),
                "end_date": str(b.end_date),
                "reason": b.reason,
                "status": b.status,
            }
            for b, rm in rows
        ]
    }


@router.post("/room-blocks", status_code=201)
async def create_room_block(
    body: RoomBlockCreate,
    request: Request,
    current: CurrentUser = Depends(require_permission("maintenance", "create")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Create OOO/OOS/HOLD block; reject if occupied or overlapping active assignments (BR-019, AT-MNT-01)."""
    if body.end_date <= body.start_date:
        raise business_rule_error("BR-019", "end_date must be after start_date.")

    room = (
        await db.execute(select(Room).where(Room.id == body.room_id, Room.hotel_id == current.hotel_id).with_for_update())
    ).scalar_one_or_none()
    if not room:
        raise not_found_error("Room not found.")

    if body.block_type == "OOO" and room.occupancy_status == "OCCUPIED":
        raise conflict_error("ROOM_OCCUPIED", "Cannot set room Out of Order while occupied. Complete a room move first.")

    # Check overlapping active room assignments
    rng = Range(body.start_date, body.end_date, bounds="[)")
    conflicts = (
        await db.execute(
            select(Reservation.booking_ref, ReservationRoom.arrival, ReservationRoom.departure)
            .join(ReservationRoom, RoomAssignment.reservation_room_id == ReservationRoom.id)
            .join(Reservation, ReservationRoom.reservation_id == Reservation.id)
            .where(
                RoomAssignment.room_id == room.id,
                RoomAssignment.is_active.is_(True),
                RoomAssignment.stay_range.op("&&")(rng),
            )
        )
    ).all()
    if body.block_type in ("OOO", "HOLD", "HOUSE_USE") and conflicts:
        raise conflict_error(
            "BLOCK_RESERVATION_CONFLICT",
            "Room has active reservation assignments overlapping the block range. Reassign them first.",
            extra={"conflicts": [{"booking_ref": b, "arrival": str(a), "departure": str(d)} for b, a, d in conflicts]},
        )

    blk = RoomBlock(
        hotel_id=current.hotel_id,
        room_id=room.id,
        block_type=body.block_type,
        start_date=body.start_date,
        end_date=body.end_date,
        block_range=rng,
        reason=body.reason,
        work_order_id=body.work_order_id,
        status="ACTIVE",
        created_by=current.user.id,
    )
    db.add(blk)
    try:
        await db.flush()
    except IntegrityError as exc:
        await db.rollback()
        raise conflict_error("BLOCK_OVERLAP", "An active block already overlaps this date range.") from exc

    # Update room inventory status & room_type_inventory.sellable for OOO/HOLD/HOUSE_USE
    if body.block_type in ("OOO", "HOLD", "HOUSE_USE"):
        if body.block_type == "OOO":
            room.inventory_status = "OOO"
        cur = body.start_date
        while cur < body.end_date:
            inv = (
                await db.execute(
                    select(RoomTypeInventory)
                    .where(RoomTypeInventory.room_type_id == room.room_type_id, RoomTypeInventory.night == cur)
                    .with_for_update()
                )
            ).scalar_one_or_none()
            if inv and inv.sellable > 0:
                inv.sellable -= 1
            cur += timedelta(days=1)
    elif body.block_type == "OOS":
        room.inventory_status = "OOS"

    await record_audit_log(
        db, hotel_id=current.hotel_id, actor_user_id=current.user.id, actor_username=current.user.username,
        action="ROOM_BLOCK_CREATED", entity_type="ROOM_BLOCK", entity_id=str(blk.id),
        changes={"room_number": room.room_number, "block_type": body.block_type, "start": str(body.start_date), "end": str(body.end_date)},
        reason=body.reason, request=request,
    )
    await db.commit()
    return {"id": str(blk.id)}


@router.get("/availability")
async def search_availability(
    arrival: date,
    departure: date,
    adults: int = Query(default=2, ge=1),
    children: int = Query(default=0, ge=0),
    room_type_id: uuid.UUID | None = None,
    rate_plan_id: uuid.UUID | None = None,
    current: CurrentUser = Depends(require_permission("reservations", "view")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Compute room-type and eligible specific-room availability (Section 6.2, AT-ROOM-04, AT-ROOM-05)."""
    if departure <= arrival:
        raise business_rule_error("BR-002", "Departure date must be later than arrival date.")

    rt_q = select(RoomType).where(RoomType.hotel_id == current.hotel_id, RoomType.is_active.is_(True))
    if room_type_id:
        rt_q = rt_q.where(RoomType.id == room_type_id)
    room_types = (await db.execute(rt_q.order_by(RoomType.code))).scalars().all()

    plans = (await db.execute(select(RatePlan).where(RatePlan.hotel_id == current.hotel_id, RatePlan.is_active.is_(True)))).scalars().all()
    selected_plan = next((p for p in plans if (rate_plan_id is None or p.id == rate_plan_id)), None)

    rng = Range(arrival, departure, bounds="[)")
    results: list[dict[str, Any]] = []

    for rt in room_types:
        if adults > rt.max_adults or children > rt.max_children or (adults + children) > (rt.max_occupancy + rt.max_extra_beds):
            continue

        # Check room_type_inventory for each night
        total_active_rt = (
            await db.execute(
                select(func.count()).select_from(Room).where(
                    Room.hotel_id == current.hotel_id,
                    Room.room_type_id == rt.id,
                    Room.inventory_status != "INACTIVE",
                )
            )
        ).scalar_one()

        min_avail = total_active_rt
        cur = arrival
        while cur < departure:
            inv = (
                await db.execute(
                    select(RoomTypeInventory).where(RoomTypeInventory.room_type_id == rt.id, RoomTypeInventory.night == cur)
                )
            ).scalar_one_or_none()
            if inv:
                avail_n = (inv.sellable + inv.overbook_limit) - inv.committed
            else:
                avail_n = total_active_rt
            min_avail = min(min_avail, avail_n)
            cur += timedelta(days=1)

        # Eligible physical rooms (not OOO/INACTIVE, no overlapping assignment, no overlapping OOO/HOLD block)
        rt_rooms = (
            await db.execute(
                select(Room).where(
                    Room.hotel_id == current.hotel_id,
                    Room.room_type_id == rt.id,
                    Room.inventory_status.in_(["ACTIVE", "OOS"]),
                ).order_by(Room.room_number)
            )
        ).scalars().all()

        assigned_ids = set(
            (await db.execute(
                select(RoomAssignment.room_id).where(RoomAssignment.is_active.is_(True), RoomAssignment.stay_range.op("&&")(rng))
            )).scalars().all()
        )
        blocked_ids = set(
            (await db.execute(
                select(RoomBlock.room_id).where(
                    RoomBlock.status == "ACTIVE",
                    RoomBlock.block_type.in_(["OOO", "HOLD", "HOUSE_USE"]),
                    RoomBlock.block_range.op("&&")(rng),
                )
            )).scalars().all()
        )
        eligible_rooms = [
            {
                "id": str(r.id),
                "room_number": r.room_number,
                "housekeeping_status": r.housekeeping_status,
                "occupancy_status": r.occupancy_status,
                "inventory_status": r.inventory_status,
            }
            for r in rt_rooms
            if r.id not in assigned_ids and r.id not in blocked_ids
        ]

        nightly_quote = []
        est_total = Decimal("0.00")
        if selected_plan:
            rate_rows = (
                await db.execute(
                    select(RoomRate).where(
                        RoomRate.hotel_id == current.hotel_id,
                        RoomRate.rate_plan_id == selected_plan.id,
                        RoomRate.room_type_id == rt.id,
                        RoomRate.is_active.is_(True),
                    )
                )
            ).scalars().all()
            ep = (
                await db.execute(
                    select(ExtraPersonRate).where(
                        ExtraPersonRate.rate_plan_id == selected_plan.id,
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
            )
            nightly_quote = [{"night": str(n.night), "rate_kind": n.rate_kind, "amount": str(n.net_amount)} for n in priced]
            est_total = sum((n.net_amount for n in priced), Decimal("0.00"))

        results.append(
            {
                "room_type_id": str(rt.id),
                "code": rt.code,
                "name_en": rt.name_en,
                "name_km": rt.name_km,
                "available_count": max(0, min_avail),
                "estimated_total": str(est_total),
                "nightly_rates": nightly_quote,
                "eligible_rooms": eligible_rooms,
            }
        )

    return {"arrival": str(arrival), "departure": str(departure), "room_types": results}
