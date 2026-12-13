from __future__ import annotations

import io
import uuid
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.auth import Employee, Hotel, User
from app.models.base import AuditLog
from app.models.billing import (
    ArAccount,
    CashierShift,
    ChargeTax,
    Folio,
    FolioCharge,
    Payment,
    PaymentAllocation,
    Refund,
)
from app.models.guests_res import (
    Company,
    Guest,
    Reservation,
    ReservationRoom,
    ReservationRoomNight,
)
from app.models.operations import (
    Expense,
    ExpenseCategory,
    HousekeepingTask,
    InventoryItem,
    MaintenanceWorkOrder,
)
from app.models.rooms import Room, RoomBlock, RoomType, RoomTypeInventory

REPORT_CATALOG: list[dict[str, Any]] = [
    {"id": "RPT-01", "name": "Daily Occupancy", "domain": "Occupancy", "measure_label": "Occupied rooms / available sellable rooms (night-based)", "period_rule": "Business date of night", "roles": ["OWNER", "GM", "FOM", "AUDITOR", "RECEPT", "ACCT"]},
    {"id": "RPT-02", "name": "Monthly Occupancy", "domain": "Occupancy", "measure_label": "Room nights occupied / room nights available (%)", "period_rule": "Business dates in month", "roles": ["OWNER", "GM", "FOM", "ACCT", "AUDITOR"]},
    {"id": "RPT-03", "name": "Room Availability", "domain": "Occupancy", "measure_label": "Sellable minus committed inventory per room type", "period_rule": "Requested night range", "roles": ["OWNER", "GM", "FOM", "RECEPT", "RESV", "AUDITOR"]},
    {"id": "RPT-04", "name": "Arrivals", "domain": "Front Office", "measure_label": "Reservation room lines arriving on selected date", "period_rule": "Arrival date = filter date", "roles": ["OWNER", "GM", "FOM", "RECEPT", "RESV", "HKSUP", "AUDITOR"]},
    {"id": "RPT-05", "name": "Departures", "domain": "Front Office", "measure_label": "In-house stays departing on date with folio balance", "period_rule": "Departure date = filter date", "roles": ["OWNER", "GM", "FOM", "RECEPT", "HKSUP", "AUDITOR"]},
    {"id": "RPT-06", "name": "Reservations", "domain": "Reservations", "measure_label": "Estimated booking value (estimate only, not posted revenue)", "period_rule": "Arrival or created date in period", "roles": ["OWNER", "GM", "FOM", "RESV", "AUDITOR"]},
    {"id": "RPT-07", "name": "Cancellations", "domain": "Reservations", "measure_label": "Cancelled reservations, room nights, and fees", "period_rule": "Cancellation or arrival date in period", "roles": ["OWNER", "GM", "FOM", "RESV", "AUDITOR"]},
    {"id": "RPT-08", "name": "No-shows", "domain": "Reservations", "measure_label": "No-show reservations and no-show rate (%)", "period_rule": "Arrival date in period", "roles": ["OWNER", "GM", "FOM", "AUDITOR"]},
    {"id": "RPT-09", "name": "Room Revenue", "domain": "Finance", "measure_label": "Posted net room revenue, excluding taxes and service charges", "period_rule": "Business date of posted charge", "roles": ["OWNER", "GM", "ACCT", "AUDITOR"]},
    {"id": "RPT-10", "name": "Total Hotel Revenue", "domain": "Finance", "measure_label": "Posted net revenue by category (taxes shown separately)", "period_rule": "Business date of posted charge", "roles": ["OWNER", "GM", "ACCT", "AUDITOR"]},
    {"id": "RPT-11", "name": "Payments", "domain": "Finance", "measure_label": "Collected payments (cash basis; not revenue) and refunds", "period_rule": "Business date of payment/refund", "roles": ["OWNER", "GM", "ACCT", "AUDITOR"]},
    {"id": "RPT-12", "name": "Cashier Shift", "domain": "Finance", "measure_label": "Opening float + cash in - cash out vs counted cash", "period_rule": "Shift business date", "roles": ["OWNER", "GM", "FOM", "ACCT", "RECEPT", "AUDITOR"]},
    {"id": "RPT-13", "name": "Outstanding Balances", "domain": "Finance", "measure_label": "Outstanding receivables (open folios + AR) as of date", "period_rule": "Point-in-time as-of date", "roles": ["OWNER", "GM", "FOM", "ACCT", "AUDITOR"]},
    {"id": "RPT-14", "name": "Expenses", "domain": "Operations", "measure_label": "Approved operating expenses (base currency equivalent)", "period_rule": "Expense date in period", "roles": ["OWNER", "GM", "ACCT", "AUDITOR"]},
    {"id": "RPT-15", "name": "Inventory", "domain": "Operations", "measure_label": "Stock on hand valued at weighted average cost (WAC)", "period_rule": "Current point-in-time stock", "roles": ["OWNER", "GM", "INVOFF", "ACCT", "AUDITOR"]},
    {"id": "RPT-16", "name": "Housekeeping", "domain": "Operations", "measure_label": "Tasks by status, average duration, and inspection pass/fail", "period_rule": "Task business date in period", "roles": ["OWNER", "GM", "HKSUP", "AUDITOR"]},
    {"id": "RPT-17", "name": "Maintenance", "domain": "Operations", "measure_label": "Work order volume, costs, and OOO room nights", "period_rule": "Created / block dates in period", "roles": ["OWNER", "GM", "FOM", "MAINT", "AUDITOR"]},
    {"id": "RPT-18", "name": "Guest History", "domain": "CRM", "measure_label": "Completed stays, nights, and posted net spend per guest", "period_rule": "All or filtered period", "roles": ["OWNER", "GM", "FOM", "AUDITOR"]},
    {"id": "RPT-19", "name": "Staff Activity", "domain": "Operations", "measure_label": "Operational action counts by staff user", "period_rule": "Audit timestamp in period", "roles": ["OWNER", "GM", "SYSADMIN", "AUDITOR"]},
    {"id": "RPT-20", "name": "Tax Summary", "domain": "Finance", "measure_label": "Taxable base and tax amount per tax definition", "period_rule": "Business date of posted charge", "roles": ["OWNER", "ACCT", "GM", "AUDITOR"]},
    {"id": "RPT-21", "name": "Profitability Estimate", "domain": "Finance", "measure_label": "Operational estimate (net revenue - approved expenses; not statutory GL)", "period_rule": "Business/expense date in period", "roles": ["OWNER", "GM", "ACCT"]},
    {"id": "RPT-22", "name": "Audit Log", "domain": "Governance", "measure_label": "Immutable security and business audit events", "period_rule": "Occurred timestamp in period", "roles": ["OWNER", "SYSADMIN", "AUDITOR"]},
]


def get_report_meta(report_id: str) -> dict[str, Any] | None:
    for r in REPORT_CATALOG:
        if r["id"] == report_id:
            return r
    return None


def _pct(num: Decimal | int, den: Decimal | int) -> str:
    d = Decimal(den)
    if d <= 0:
        return "0.0"
    return str(((Decimal(num) / d) * Decimal("100")).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


async def run_report(
    db: AsyncSession,
    hotel_id: uuid.UUID,
    report_id: str,
    date_from: date,
    date_to: date,
    room_type_id: uuid.UUID | None = None,
) -> dict[str, Any]:
    meta = get_report_meta(report_id)
    if not meta:
        raise ValueError(f"Unknown report {report_id}")

    hotel = (await db.execute(select(Hotel).where(Hotel.id == hotel_id))).scalar_one()
    columns: list[str] = []
    rows: list[list[Any]] = []
    summary: dict[str, Any] = {}

    if report_id == "RPT-01":
        # Daily Occupancy for date_from
        rooms = (await db.execute(select(Room).where(Room.hotel_id == hotel_id, Room.inventory_status != "INACTIVE"))).scalars().all()
        ooo_ids = set(
            (await db.execute(
                select(RoomBlock.room_id).where(
                    RoomBlock.hotel_id == hotel_id,
                    RoomBlock.status == "ACTIVE",
                    RoomBlock.block_type == "OOO",
                    RoomBlock.start_date <= date_from,
                    RoomBlock.end_date > date_from,
                )
            )).scalars().all()
        )
        rts = {rt.id: rt for rt in (await db.execute(select(RoomType).where(RoomType.hotel_id == hotel_id))).scalars().all()}
        occ_lines = (
            await db.execute(
                select(ReservationRoom).where(
                    ReservationRoom.hotel_id == hotel_id,
                    ReservationRoom.status == "CHECKED_IN",
                    ReservationRoom.arrival <= date_from,
                    ReservationRoom.departure > date_from,
                )
            )
        ).scalars().all()
        occ_by_rt: dict[uuid.UUID, int] = {}
        for l in occ_lines:
            occ_by_rt[l.room_type_id] = occ_by_rt.get(l.room_type_id, 0) + 1

        columns = ["Room Type", "Total Rooms", "OOO", "Available", "Occupied", "Occupancy %"]
        tot_r = tot_ooo = tot_avail = tot_occ = 0
        for rt_id, rt in rts.items():
            rt_rooms = [r for r in rooms if r.room_type_id == rt_id]
            r_cnt = len(rt_rooms)
            ooo_cnt = sum(1 for r in rt_rooms if r.id in ooo_ids)
            avail = max(0, r_cnt - ooo_cnt)
            occ = occ_by_rt.get(rt_id, 0)
            tot_r += r_cnt
            tot_ooo += ooo_cnt
            tot_avail += avail
            tot_occ += occ
            rows.append([rt.name_en, r_cnt, ooo_cnt, avail, occ, f"{_pct(occ, avail)}%"])
        summary = {
            "Business Date": str(date_from),
            "Total Active Rooms": tot_r,
            "OOO Rooms": tot_ooo,
            "Available Rooms": tot_avail,
            "Occupied Rooms": tot_occ,
            "Occupancy Rate": f"{_pct(tot_occ, tot_avail)}%",
        }

    elif report_id == "RPT-02":
        # Monthly Occupancy over [date_from, date_to]
        columns = ["Date", "Available Room Nights", "Occupied Room Nights", "Occupancy %"]
        active_rooms = (await db.execute(select(func.count()).select_from(Room).where(Room.hotel_id == hotel_id, Room.inventory_status != "INACTIVE"))).scalar_one()
        cur = date_from
        sum_avail = 0
        sum_occ = 0
        while cur <= date_to:
            ooo_cnt = (
                await db.execute(
                    select(func.count(func.distinct(RoomBlock.room_id))).where(
                        RoomBlock.hotel_id == hotel_id,
                        RoomBlock.status == "ACTIVE",
                        RoomBlock.block_type == "OOO",
                        RoomBlock.start_date <= cur,
                        RoomBlock.end_date > cur,
                    )
                )
            ).scalar_one()
            avail = max(0, active_rooms - ooo_cnt)
            occ = (
                await db.execute(
                    select(func.count()).select_from(ReservationRoom).where(
                        ReservationRoom.hotel_id == hotel_id,
                        ReservationRoom.status.in_(["CHECKED_IN", "CHECKED_OUT"]),
                        ReservationRoom.arrival <= cur,
                        ReservationRoom.departure > cur,
                    )
                )
            ).scalar_one()
            sum_avail += avail
            sum_occ += occ
            rows.append([str(cur), avail, occ, f"{_pct(occ, avail)}%"])
            cur += timedelta(days=1)
        summary = {
            "Period": f"{date_from} to {date_to}",
            "Room Nights Available": sum_avail,
            "Room Nights Occupied": sum_occ,
            "Occupancy Rate": f"{_pct(sum_occ, sum_avail)}%",
        }

    elif report_id == "RPT-03":
        columns = ["Night", "Room Type", "Sellable", "Committed", "Available"]
        rts = {rt.id: rt.name_en for rt in (await db.execute(select(RoomType).where(RoomType.hotel_id == hotel_id))).scalars().all()}
        q = select(RoomTypeInventory).where(
            RoomTypeInventory.hotel_id == hotel_id,
            RoomTypeInventory.night >= date_from,
            RoomTypeInventory.night <= date_to,
        )
        if room_type_id:
            q = q.where(RoomTypeInventory.room_type_id == room_type_id)
        inv_rows = (await db.execute(q.order_by(RoomTypeInventory.night))).scalars().all()
        for r in inv_rows:
            rows.append([str(r.night), rts.get(r.room_type_id, str(r.room_type_id)), r.sellable, r.committed, r.sellable - r.committed])
        summary = {"Rows": len(rows), "Period": f"{date_from} to {date_to}"}

    elif report_id in ("RPT-04", "RPT-05"):
        is_arr = report_id == "RPT-04"
        columns = ["Booking Ref", "Guest", "Room Type", "Arrival", "Departure", "Status", "Adults/Children"]
        q = (
            select(ReservationRoom, Reservation, Guest, RoomType)
            .join(Reservation, ReservationRoom.reservation_id == Reservation.id)
            .join(Guest, Reservation.primary_guest_id == Guest.id)
            .join(RoomType, ReservationRoom.room_type_id == RoomType.id)
            .where(ReservationRoom.hotel_id == hotel_id)
        )
        if is_arr:
            q = q.where(ReservationRoom.arrival >= date_from, ReservationRoom.arrival <= date_to)
        else:
            q = q.where(ReservationRoom.departure >= date_from, ReservationRoom.departure <= date_to)
        res_rows = (await db.execute(q)).all()
        for rr, res, g, rt in res_rows:
            rows.append([res.booking_ref, f"{g.first_name} {g.last_name}", rt.name_en, str(rr.arrival), str(rr.departure), rr.status, f"{rr.adults}/{rr.children}"])
        summary = {"Count": len(rows), "Date Range": f"{date_from} to {date_to}"}

    elif report_id in ("RPT-06", "RPT-07", "RPT-08"):
        columns = ["Booking Ref", "Guest", "Status", "Source", "Estimated Total (Estimate)", "Cancel Fee"]
        q = (
            select(Reservation, Guest)
            .join(Guest, Reservation.primary_guest_id == Guest.id)
            .where(Reservation.hotel_id == hotel_id)
        )
        if report_id == "RPT-07":
            q = q.where(Reservation.status == "CANCELLED")
        elif report_id == "RPT-08":
            q = q.where(Reservation.status == "NO_SHOW")
        res_rows = (await db.execute(q)).all()
        est_sum = Decimal("0.00")
        for res, g in res_rows:
            est_sum += res.estimated_total
            rows.append([res.booking_ref, f"{g.first_name} {g.last_name}", res.status, res.source, str(res.estimated_total), str(res.cancellation_fee)])
        summary = {"Reservations": len(rows), "Total Estimated Value (Not Revenue)": f"{est_sum:.2f} USD"}

    elif report_id in ("RPT-09", "RPT-10"):
        columns = ["Business Date", "Category", "Description", "Net Revenue (Excl. Tax)", "Taxes & Service Charge", "Gross"]
        q = select(FolioCharge).where(
            FolioCharge.hotel_id == hotel_id,
            FolioCharge.status == "POSTED",
            FolioCharge.business_date >= date_from,
            FolioCharge.business_date <= date_to,
        )
        if report_id == "RPT-09":
            q = q.where(FolioCharge.category.in_(["ROOM", "EXTRA_PERSON"]))
        charges = (await db.execute(q.order_by(FolioCharge.business_date))).scalars().all()
        net_sum = Decimal("0.00")
        tax_sum = Decimal("0.00")
        for c in charges:
            net_sum += c.net_amount
            tax_sum += c.tax_amount
            rows.append([str(c.business_date), c.category, c.description, str(c.net_amount), str(c.tax_amount), str(c.gross_amount)])
        summary = {
            "Posted Net Revenue (Excl. Tax)": f"{net_sum:.2f} USD",
            "Taxes & Service Charges (Separate)": f"{tax_sum:.2f} USD",
            "Gross Charges": f"{(net_sum + tax_sum):.2f} USD",
        }

    elif report_id == "RPT-11":
        columns = ["Business Date", "Receipt No", "Method", "Tendered", "Rate", "Base Equiv (USD)", "Status"]
        pays = (
            await db.execute(
                select(Payment)
                .where(Payment.hotel_id == hotel_id, Payment.business_date >= date_from, Payment.business_date <= date_to)
                .order_by(Payment.business_date)
            )
        ).scalars().all()
        collected = Decimal("0.00")
        for p in pays:
            if p.status == "POSTED":
                collected += p.base_amount
            rows.append([str(p.business_date), p.receipt_number, p.method, f"{p.tendered_amount} {p.tendered_currency}", str(p.exchange_rate_value), str(p.base_amount), p.status])
        ref_sum = (
            await db.execute(
                select(func.coalesce(func.sum(Refund.amount), 0)).where(
                    Refund.hotel_id == hotel_id,
                    Refund.status == "COMPLETED",
                    Refund.business_date >= date_from,
                    Refund.business_date <= date_to,
                )
            )
        ).scalar_one()
        summary = {
            "Collected Payments (Cash Basis)": f"{collected:.2f} USD",
            "Completed Refunds": f"{Decimal(ref_sum):.2f} USD",
            "Net Collected": f"{(collected - Decimal(ref_sum)):.2f} USD",
        }

    elif report_id == "RPT-12":
        columns = ["Business Date", "Cashier", "Status", "Opening Float", "Expected Cash", "Counted Cash", "Variance"]
        shifts = (
            await db.execute(
                select(CashierShift, User)
                .join(User, CashierShift.user_id == User.id)
                .where(CashierShift.hotel_id == hotel_id, CashierShift.business_date >= date_from, CashierShift.business_date <= date_to)
            )
        ).all()
        for s, u in shifts:
            rows.append([str(s.business_date), u.display_name, s.status, str(s.opening_float), str(s.expected_cash or {}), str(s.counted_cash or {}), str(s.variance or {})])
        summary = {"Shifts": len(rows)}

    elif report_id == "RPT-13":
        columns = ["Folio Number", "Type", "Status", "Charges + Tax", "Payments", "Refunds", "Outstanding Balance"]
        folios = (await db.execute(select(Folio).where(Folio.hotel_id == hotel_id))).scalars().all()
        tot_bal = Decimal("0.00")
        for f in folios:
            chg_tot = sum((c.gross_amount for c in f.charges if c.status == "POSTED"), Decimal("0.00"))
            alloc_tot = Decimal(
                (await db.execute(select(func.coalesce(func.sum(PaymentAllocation.amount), 0)).where(PaymentAllocation.folio_id == f.id))).scalar_one()
            )
            ref_tot = Decimal(
                (await db.execute(select(func.coalesce(func.sum(Refund.amount), 0)).where(Refund.folio_id == f.id, Refund.status == "COMPLETED"))).scalar_one()
            )
            bal = chg_tot - alloc_tot + ref_tot
            if bal != 0:
                tot_bal += bal
                rows.append([f.folio_number, f.folio_type, f.status, f"{chg_tot:.2f}", f"{alloc_tot:.2f}", f"{ref_tot:.2f}", f"{bal:.2f}"])
        summary = {"Total Outstanding Receivables": f"{tot_bal:.2f} USD", "Open Balances Count": len(rows)}

    elif report_id == "RPT-14":
        columns = ["Expense No", "Date", "Category", "Payee", "Method", "Amount", "Base USD", "Status"]
        exps = (
            await db.execute(
                select(Expense, ExpenseCategory)
                .join(ExpenseCategory, Expense.category_id == ExpenseCategory.id)
                .where(Expense.hotel_id == hotel_id, Expense.expense_date >= date_from, Expense.expense_date <= date_to)
            )
        ).all()
        tot_app = Decimal("0.00")
        for e, cat in exps:
            if e.status == "APPROVED":
                tot_app += e.base_amount
            rows.append([e.expense_number, str(e.expense_date), cat.name_en, e.payee, e.payment_method, f"{e.amount} {e.currency}", str(e.base_amount), e.status])
        summary = {"Approved Operating Expenses": f"{tot_app:.2f} USD"}

    elif report_id == "RPT-15":
        columns = ["SKU", "Item Name", "Location", "Qty On Hand", "Reorder Level", "Avg Unit Cost", "Stock Value (WAC)"]
        items = (await db.execute(select(InventoryItem).where(InventoryItem.hotel_id == hotel_id, InventoryItem.is_active.is_(True)))).scalars().all()
        tot_val = Decimal("0.00")
        low_cnt = 0
        for it in items:
            val = (it.qty_on_hand * it.avg_unit_cost).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            tot_val += val
            if it.qty_on_hand <= it.reorder_level:
                low_cnt += 1
            rows.append([it.sku, it.name_en, it.storage_location, str(it.qty_on_hand), str(it.reorder_level), str(it.avg_unit_cost), str(val)])
        summary = {"Total Inventory Value (WAC)": f"{tot_val:.2f} USD", "Below Reorder Items": low_cnt}

    elif report_id == "RPT-16":
        columns = ["Date", "Room", "Task Type", "Status", "Priority"]
        tasks = (
            await db.execute(
                select(HousekeepingTask, Room)
                .join(Room, HousekeepingTask.room_id == Room.id)
                .where(HousekeepingTask.hotel_id == hotel_id, HousekeepingTask.business_date >= date_from, HousekeepingTask.business_date <= date_to)
            )
        ).all()
        for t, rm in tasks:
            rows.append([str(t.business_date), rm.room_number, t.task_type, t.status, t.priority])
        summary = {"Total Tasks": len(rows)}

    elif report_id == "RPT-17":
        columns = ["WO No", "Title", "Location", "Priority", "Status", "Labour Cost", "Contractor Cost"]
        wos = (await db.execute(select(MaintenanceWorkOrder).where(MaintenanceWorkOrder.hotel_id == hotel_id))).scalars().all()
        tot_cost = Decimal("0.00")
        for w in wos:
            tot_cost += w.labour_cost + w.contractor_cost
            rows.append([w.work_order_number, w.title, w.location, w.priority, w.status, str(w.labour_cost), str(w.contractor_cost)])
        summary = {"Work Orders": len(rows), "Total Maintenance Cost": f"{tot_cost:.2f} USD"}

    elif report_id == "RPT-18":
        columns = ["Guest Name", "Nationality", "VIP", "Reservations", "Status"]
        guests = (await db.execute(select(Guest).where(Guest.hotel_id == hotel_id, Guest.status == "ACTIVE").limit(200))).scalars().all()
        for g in guests:
            cnt = (await db.execute(select(func.count()).select_from(Reservation).where(Reservation.primary_guest_id == g.id))).scalar_one()
            rows.append([f"{g.first_name} {g.last_name}", g.nationality or "-", "Yes" if g.vip_flag else "No", cnt, g.status])
        summary = {"Guests Listed": len(rows)}

    elif report_id == "RPT-19":
        columns = ["Username", "Action", "Count"]
        agg = (
            await db.execute(
                select(AuditLog.actor_username, AuditLog.action, func.count(AuditLog.id))
                .where(AuditLog.hotel_id == hotel_id)
                .group_by(AuditLog.actor_username, AuditLog.action)
                .limit(200)
            )
        ).all()
        for uname, act, cnt in agg:
            rows.append([uname or "system", act, cnt])
        summary = {"Activity Groups": len(rows)}

    elif report_id == "RPT-20":
        columns = ["Tax Code", "Tax Name", "Rate", "Taxable Base (USD)", "Tax Amount (USD)"]
        agg = (
            await db.execute(
                select(
                    ChargeTax.tax_code,
                    ChargeTax.tax_name,
                    ChargeTax.rate,
                    func.sum(ChargeTax.base_amount),
                    func.sum(ChargeTax.tax_amount),
                )
                .join(FolioCharge, ChargeTax.charge_id == FolioCharge.id)
                .where(
                    FolioCharge.hotel_id == hotel_id,
                    FolioCharge.status == "POSTED",
                    FolioCharge.business_date >= date_from,
                    FolioCharge.business_date <= date_to,
                )
                .group_by(ChargeTax.tax_code, ChargeTax.tax_name, ChargeTax.rate)
            )
        ).all()
        tot_tax = Decimal("0.00")
        for code, name, rate, base_s, tax_s in agg:
            tot_tax += Decimal(tax_s or 0)
            rows.append([code, name, f"{(Decimal(rate) * 100):.2f}%", f"{Decimal(base_s or 0):.2f}", f"{Decimal(tax_s or 0):.2f}"])
        summary = {"Total Tax Collected/Billed": f"{tot_tax:.2f} USD"}

    elif report_id == "RPT-21":
        net_rev = Decimal(
            (await db.execute(
                select(func.coalesce(func.sum(FolioCharge.net_amount), 0)).where(
                    FolioCharge.hotel_id == hotel_id,
                    FolioCharge.status == "POSTED",
                    FolioCharge.business_date >= date_from,
                    FolioCharge.business_date <= date_to,
                )
            )).scalar_one()
        )
        app_exp = Decimal(
            (await db.execute(
                select(func.coalesce(func.sum(Expense.base_amount), 0)).where(
                    Expense.hotel_id == hotel_id,
                    Expense.status == "APPROVED",
                    Expense.expense_date >= date_from,
                    Expense.expense_date <= date_to,
                )
            )).scalar_one()
        )
        est_profit = net_rev - app_exp
        columns = ["Line Item", "Amount (USD)", "Notes"]
        rows = [
            ["Posted Net Revenue (Excl. Tax)", f"{net_rev:.2f}", "Room + Service charges"],
            ["Approved Operating Expenses", f"{app_exp:.2f}", "Approved expenses in period"],
            ["Estimated Operating Result", f"{est_profit:.2f}", "Operational estimate (not statutory GL)"],
        ]
        summary = {"Estimated Operating Profit": f"{est_profit:.2f} USD"}

    elif report_id == "RPT-22":
        columns = ["Occurred At", "Actor", "Action", "Entity", "Entity ID", "Reason"]
        logs = (
            await db.execute(
                select(AuditLog)
                .where(AuditLog.hotel_id == hotel_id)
                .order_by(AuditLog.occurred_at.desc())
                .limit(200)
            )
        ).scalars().all()
        for l in logs:
            rows.append([l.occurred_at.isoformat(), l.actor_username or "system", l.action, l.entity_type, l.entity_id or "-", l.reason or "-"])
        summary = {"Audit Entries": len(rows)}

    return {
        "report_id": report_id,
        "meta": meta,
        "hotel": {"name_en": hotel.name_en, "name_km": hotel.name_km},
        "filters": {"date_from": str(date_from), "date_to": str(date_to)},
        "columns": columns,
        "rows": rows,
        "summary": summary,
    }


def export_report_excel(report_data: dict[str, Any], actor_name: str) -> bytes:
    """Export typed Excel workbook with Parameters sheet (NFR-CMP-004, Section 12.3)."""
    wb = Workbook()
    ws = wb.active
    ws.title = report_data["report_id"]

    header_fill = PatternFill(start_color="0F766E", end_color="0F766E", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True)

    ws.append([f"{report_data['report_id']} — {report_data['meta']['name']}"])
    ws["A1"].font = Font(bold=True, size=14)
    ws.append([f"Measure: {report_data['meta']['measure_label']}"])
    ws.append([f"Period Rule: {report_data['meta']['period_rule']}"])
    ws.append([])

    columns = report_data["columns"]
    ws.append(columns)
    header_row_idx = ws.max_row
    for col_idx in range(1, len(columns) + 1):
        cell = ws.cell(row=header_row_idx, column=col_idx)
        cell.fill = header_fill
        cell.font = header_font

    for r in report_data["rows"]:
        typed_row: list[Any] = []
        for val in r:
            if isinstance(val, (int, float, Decimal)):
                typed_row.append(float(val) if isinstance(val, Decimal) else val)
            else:
                typed_row.append(str(val))
        ws.append(typed_row)

    ws.append([])
    for k, v in report_data["summary"].items():
        ws.append([k, str(v)])

    params_ws = wb.create_sheet(title="Parameters")
    params_ws.append(["Parameter", "Value"])
    params_ws.append(["Report ID", report_data["report_id"]])
    params_ws.append(["Report Name", report_data["meta"]["name"]])
    params_ws.append(["Hotel", report_data["hotel"]["name_en"]])
    params_ws.append(["Date From", report_data["filters"]["date_from"]])
    params_ws.append(["Date To", report_data["filters"]["date_to"]])
    params_ws.append(["Generated By", actor_name])
    params_ws.append(["Generated At (UTC)", datetime.now(timezone.utc).isoformat()])

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
