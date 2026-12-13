from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP
from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import CurrentUser, require_permission
from app.models.auth import Hotel
from app.models.billing import Folio, FolioCharge, Payment, PaymentAllocation, Refund
from app.models.guests_res import Guest, Reservation, ReservationRoom
from app.models.operations import (
    Expense,
    HousekeepingTask,
    InventoryItem,
    MaintenanceWorkOrder,
)
from app.models.rooms import Room, RoomBlock, RoomType

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


def _resolve_period(
    preset: str,
    bdate: date,
    custom_from: date | None,
    custom_to: date | None,
) -> tuple[date, date]:
    if preset == "yesterday":
        d = bdate - timedelta(days=1)
        return d, d
    if preset == "this_week":
        start = bdate - timedelta(days=bdate.weekday())
        return start, bdate
    if preset == "this_month":
        start = bdate.replace(day=1)
        next_month = (start.replace(day=28) + timedelta(days=4)).replace(day=1)
        end = next_month - timedelta(days=1)
        return start, end
    if preset == "custom" and custom_from and custom_to:
        return custom_from, custom_to
    return bdate, bdate


@router.get("")
async def get_dashboard(
    period: str = Query(default="today", pattern="^(today|yesterday|this_week|this_month|custom)$"),
    date_from: date | None = None,
    date_to: date | None = None,
    current: CurrentUser = Depends(require_permission("dashboard", "view")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    hotel = (await db.execute(select(Hotel).where(Hotel.id == current.hotel_id))).scalar_one()
    bdate = hotel.business_date
    p_from, p_to = _resolve_period(period, bdate, date_from, date_to)

    can_finance = current.can("folios", "view") or current.can("payments", "view") or "OWNER" in current.role_codes or "GM" in current.role_codes or "ACCT" in current.role_codes
    can_hk = current.can("housekeeping", "view") or current.can("rooms", "view")
    can_res = current.can("reservations", "view") or current.can("front_office", "view")
    can_inv = current.can("inventory", "view")
    can_mnt = current.can("maintenance", "view")

    # Always compute room & HK status counts if permitted
    rooms = (await db.execute(select(Room).where(Room.hotel_id == current.hotel_id, Room.inventory_status != "INACTIVE"))).scalars().all()
    ooo_ids = set(
        (await db.execute(
            select(RoomBlock.room_id).where(
                RoomBlock.hotel_id == current.hotel_id,
                RoomBlock.status == "ACTIVE",
                RoomBlock.block_type == "OOO",
                RoomBlock.start_date <= bdate,
                RoomBlock.end_date > bdate,
            )
        )).scalars().all()
    )
    total_rooms = len(rooms)
    ooo_rooms = sum(1 for r in rooms if r.id in ooo_ids or r.inventory_status == "OOO")
    available_rooms = max(0, total_rooms - ooo_rooms)
    occupied_rooms = sum(1 for r in rooms if r.occupancy_status == "OCCUPIED")
    occ_rate = (
        str(((Decimal(occupied_rooms) / Decimal(available_rooms)) * Decimal("100")).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))
        if available_rooms > 0
        else "0.0"
    )

    payload: dict[str, Any] = {
        "calculated_at": datetime.now(timezone.utc).isoformat(),
        "business_date": str(bdate),
        "period": {"preset": period, "from": str(p_from), "to": str(p_to)},
        "scope": current.scope_for("dashboard"),
    }

    if can_hk or can_res or can_mnt:
        hk_counts = {"DIRTY": 0, "CLEANING": 0, "CLEAN": 0, "INSPECTED": 0}
        for r in rooms:
            hk_counts[r.housekeeping_status] = hk_counts.get(r.housekeeping_status, 0) + 1

        hk_tasks = (
            await db.execute(
                select(HousekeepingTask.status, func.count())
                .where(HousekeepingTask.hotel_id == current.hotel_id, HousekeepingTask.business_date == bdate)
                .group_by(HousekeepingTask.status)
            )
        ).all()
        payload["housekeeping"] = {
            "room_status_counts": hk_counts,
            "task_counts": {st: cnt for st, cnt in hk_tasks},
        }

    if can_res or can_hk:
        arriving_lines = (
            await db.execute(
                select(ReservationRoom).where(
                    ReservationRoom.hotel_id == current.hotel_id,
                    ReservationRoom.arrival == bdate,
                    ReservationRoom.status.in_(["CONFIRMED", "GUARANTEED", "CHECKED_IN"]),
                )
            )
        ).scalars().all()
        departing_lines = (
            await db.execute(
                select(ReservationRoom).where(
                    ReservationRoom.hotel_id == current.hotel_id,
                    ReservationRoom.departure == bdate,
                    ReservationRoom.status.in_(["CHECKED_IN", "CHECKED_OUT"]),
                )
            )
        ).scalars().all()
        arrivals_expected = sum(1 for l in arriving_lines if l.status in ("CONFIRMED", "GUARANTEED"))
        arrivals_completed = sum(1 for l in arriving_lines if l.status == "CHECKED_IN")
        departures_expected = sum(1 for l in departing_lines if l.status == "CHECKED_IN")
        departures_completed = sum(1 for l in departing_lines if l.status == "CHECKED_OUT")
        vacant_remaining = max(0, available_rooms - occupied_rooms - arrivals_expected)

        payload["occupancy"] = {
            "total_rooms": total_rooms,
            "ooo_rooms": ooo_rooms,
            "available_rooms": available_rooms,
            "occupied_rooms": occupied_rooms,
            "reserved_arriving": len(arriving_lines),
            "vacant_remaining": vacant_remaining,
            "occupancy_rate": occ_rate,
            "arrivals_expected": arrivals_expected,
            "arrivals_completed": arrivals_completed,
            "departures_expected": departures_expected,
            "departures_completed": departures_completed,
        }

    if can_mnt:
        open_wo = (
            await db.execute(
                select(func.count()).select_from(MaintenanceWorkOrder).where(
                    MaintenanceWorkOrder.hotel_id == current.hotel_id,
                    MaintenanceWorkOrder.status.in_(["OPEN", "ASSIGNED", "IN_PROGRESS", "ON_HOLD"]),
                )
            )
        ).scalar_one()
        critical_wo = (
            await db.execute(
                select(func.count()).select_from(MaintenanceWorkOrder).where(
                    MaintenanceWorkOrder.hotel_id == current.hotel_id,
                    MaintenanceWorkOrder.priority.in_(["CRITICAL", "HIGH"]),
                    MaintenanceWorkOrder.status.in_(["OPEN", "ASSIGNED", "IN_PROGRESS"]),
                )
            )
        ).scalar_one()
        payload["maintenance"] = {"open_work_orders": open_wo, "high_critical_open": critical_wo}

    if can_inv:
        low_items = (
            await db.execute(
                select(InventoryItem)
                .where(
                    InventoryItem.hotel_id == current.hotel_id,
                    InventoryItem.is_active.is_(True),
                    InventoryItem.qty_on_hand <= InventoryItem.reorder_level,
                )
                .limit(8)
            )
        ).scalars().all()
        payload["reorder_queue"] = [
            {
                "id": str(it.id),
                "sku": it.sku,
                "name_en": it.name_en,
                "qty_on_hand": str(it.qty_on_hand),
                "reorder_level": str(it.reorder_level),
                "unit_code": it.unit_code,
            }
            for it in low_items
        ]

    # Financial widgets strictly excluded for non-financial roles (AT-DASH-03)
    if can_finance:
        charges = (
            await db.execute(
                select(FolioCharge).where(
                    FolioCharge.hotel_id == current.hotel_id,
                    FolioCharge.status == "POSTED",
                    FolioCharge.business_date >= p_from,
                    FolioCharge.business_date <= p_to,
                )
            )
        ).scalars().all()
        room_rev = sum((c.net_amount for c in charges if c.category in ("ROOM", "EXTRA_PERSON")), Decimal("0.00"))
        svc_rev = sum((c.net_amount for c in charges if c.category not in ("ROOM", "EXTRA_PERSON")), Decimal("0.00"))
        total_rev = room_rev + svc_rev

        pays = (
            await db.execute(
                select(Payment).where(
                    Payment.hotel_id == current.hotel_id,
                    Payment.status == "POSTED",
                    Payment.business_date >= p_from,
                    Payment.business_date <= p_to,
                )
            )
        ).scalars().all()
        collected_total = sum((p.base_amount for p in pays), Decimal("0.00"))
        by_method: dict[str, Decimal] = {}
        for p in pays:
            by_method[p.method] = by_method.get(p.method, Decimal("0.00")) + p.base_amount

        open_folios = (await db.execute(select(Folio).where(Folio.hotel_id == current.hotel_id, Folio.status.in_(["OPEN", "TRANSFERRED_AR"])))).scalars().all()
        outstanding_inhouse = Decimal("0.00")
        outstanding_ar = Decimal("0.00")
        for f in open_folios:
            chg_tot = sum((c.gross_amount for c in f.charges if c.status == "POSTED"), Decimal("0.00"))
            alloc = Decimal((await db.execute(select(func.coalesce(func.sum(PaymentAllocation.amount), 0)).where(PaymentAllocation.folio_id == f.id))).scalar_one())
            ref = Decimal((await db.execute(select(func.coalesce(func.sum(Refund.amount), 0)).where(Refund.folio_id == f.id, Refund.status == "COMPLETED"))).scalar_one())
            bal = chg_tot - alloc + ref
            if f.folio_type == "COMPANY" or f.status == "TRANSFERRED_AR":
                outstanding_ar += bal
            else:
                outstanding_inhouse += bal

        # 7-day trend series for revenue vs expense chart
        trend_days: list[dict[str, Any]] = []
        for off in range(6, -1, -1):
            d = bdate - timedelta(days=off)
            d_rev = Decimal(
                (await db.execute(
                    select(func.coalesce(func.sum(FolioCharge.net_amount), 0)).where(
                        FolioCharge.hotel_id == current.hotel_id,
                        FolioCharge.status == "POSTED",
                        FolioCharge.business_date == d,
                    )
                )).scalar_one()
            )
            d_exp = Decimal(
                (await db.execute(
                    select(func.coalesce(func.sum(Expense.base_amount), 0)).where(
                        Expense.hotel_id == current.hotel_id,
                        Expense.status == "APPROVED",
                        Expense.expense_date == d,
                    )
                )).scalar_one()
            )
            trend_days.append({"date": str(d), "revenue": float(d_rev), "expense": float(d_exp)})

        recent_pays = (
            await db.execute(
                select(Payment).where(Payment.hotel_id == current.hotel_id).order_by(Payment.paid_at.desc()).limit(6)
            )
        ).scalars().all()

        payload["finance"] = {
            "revenue_label": "Posted net revenue excluding taxes",
            "room_revenue": f"{room_rev:.2f}",
            "service_revenue": f"{svc_rev:.2f}",
            "total_revenue": f"{total_rev:.2f}",
            "payments_collected_total": f"{collected_total:.2f}",
            "payments_by_method": {k: f"{v:.2f}" for k, v in by_method.items()},
            "outstanding_inhouse": f"{outstanding_inhouse:.2f}",
            "outstanding_ar": f"{outstanding_ar:.2f}",
            "trend_7d": trend_days,
            "recent_collections": [
                {
                    "id": str(p.id),
                    "receipt_number": p.receipt_number,
                    "method": p.method,
                    "tendered": f"{p.tendered_amount} {p.tendered_currency}",
                    "base_amount": f"{p.base_amount:.2f}",
                    "status": p.status,
                    "paid_at": p.paid_at.isoformat(),
                }
                for p in recent_pays
            ],
        }

    return payload
