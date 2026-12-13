from __future__ import annotations

import uuid
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from typing import Any

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import CurrentUser, require_permission
from app.core.exceptions import business_rule_error, conflict_error, not_found_error
from app.models.auth import Department, Employee, Hotel
from app.models.operations import (
    DamageReport,
    Equipment,
    HousekeepingTask,
    Inspection,
    InventoryItem,
    InventoryTransaction,
    LostFoundItem,
    MaintenanceWorkOrder,
    Notification,
    PreventiveSchedule,
    RoomStatusLog,
    WorkOrderPart,
)
from app.models.rooms import Room, RoomBlock, RoomTypeInventory
from app.services.common import next_document_number, record_audit_log

router = APIRouter(tags=["housekeeping_maintenance"])


class HkTaskCreateBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    room_id: uuid.UUID
    task_type: str = Field(default="DEPARTURE", pattern="^(DEPARTURE|STAYOVER|TOUCH_UP|REWORK|POST_MAINTENANCE)$")
    priority: str = Field(default="NORMAL", pattern="^(LOW|NORMAL|HIGH|RUSH)$")
    assigned_to_employee_id: uuid.UUID | None = None
    notes: str | None = None


class HkTaskActionBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    action: str = Field(pattern="^(ASSIGN|START|PAUSE|COMPLETE|CANCEL)$")
    assigned_to_employee_id: uuid.UUID | None = None
    notes: str | None = None


class HkInspectionBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    task_id: uuid.UUID
    result: str = Field(pattern="^(PASS|FAIL)$")
    notes: str | None = None


class DndFlagsBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    dnd_flag: bool
    refused_service_flag: bool


class LostFoundBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    room_id: uuid.UUID | None = None
    found_date: date
    finder_name: str = Field(min_length=2, max_length=120)
    description: str = Field(min_length=2)
    storage_location: str = Field(min_length=2, max_length=120)


class DamageReportBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    room_id: uuid.UUID
    description: str = Field(min_length=2)
    photo_file_id: uuid.UUID | None = None
    create_work_order: bool = True
    estimated_charge: Decimal | None = Field(default=None, ge=0)


class WorkOrderCreateBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    room_id: uuid.UUID | None = None
    equipment_id: uuid.UUID | None = None
    location: str = Field(min_length=2, max_length=160)
    category: str = Field(default="GENERAL", max_length=40)
    priority: str = Field(default="MEDIUM", pattern="^(CRITICAL|HIGH|MEDIUM|LOW)$")
    title: str = Field(min_length=2, max_length=200)
    description: str = Field(min_length=2)
    due_date: date | None = None


class WorkOrderUpdateBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: str | None = Field(default=None, pattern="^(OPEN|ASSIGNED|IN_PROGRESS|ON_HOLD|COMPLETED|VERIFIED|CANCELLED)$")
    assigned_to_employee_id: uuid.UUID | None = None
    contractor_name: str | None = None
    labour_cost: Decimal | None = Field(default=None, ge=0)
    contractor_cost: Decimal | None = Field(default=None, ge=0)
    completion_notes: str | None = None


class WorkOrderPartBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    item_id: uuid.UUID
    quantity: Decimal = Field(gt=0)


class EquipmentCreateBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    asset_tag: str = Field(min_length=2, max_length=40)
    name: str = Field(min_length=2, max_length=160)
    equipment_type: str = Field(min_length=2, max_length=60)
    room_id: uuid.UUID | None = None
    location: str = Field(min_length=2, max_length=120)
    supplier_name: str | None = None
    warranty_until: date | None = None
    service_interval_days: int | None = Field(default=None, ge=1)


@router.get("/housekeeping/tasks")
async def list_hk_tasks(
    status_filter: str | None = None,
    current: CurrentUser = Depends(require_permission("housekeeping", "view")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    q = select(HousekeepingTask).where(HousekeepingTask.hotel_id == current.hotel_id)
    if status_filter:
        q = q.where(HousekeepingTask.status == status_filter)
    tasks = (await db.execute(q.order_by(HousekeepingTask.business_date.desc(), HousekeepingTask.created_at.desc()).limit(150))).scalars().all()
    rooms = {r.id: r for r in (await db.execute(select(Room).where(Room.hotel_id == current.hotel_id))).scalars().all()}
    emps = {e.id: f"{e.first_name} {e.last_name}" for e in (await db.execute(select(Employee).where(Employee.hotel_id == current.hotel_id))).scalars().all()}

    # If HKSTAFF with scope='own', filter to their linked employee
    my_emp = (await db.execute(select(Employee).where(Employee.user_id == current.user.id))).scalar_one_or_none()
    if current.scope_for("housekeeping") == "own" and my_emp:
        tasks = [t for t in tasks if t.assigned_to_employee_id == my_emp.id]

    return {
        "items": [
            {
                "id": str(t.id),
                "room_id": str(t.room_id),
                "room_number": rooms[t.room_id].room_number if t.room_id in rooms else "",
                "room_hk_status": rooms[t.room_id].housekeeping_status if t.room_id in rooms else "",
                "room_occ_status": rooms[t.room_id].occupancy_status if t.room_id in rooms else "",
                "task_type": t.task_type,
                "priority": t.priority,
                "business_date": str(t.business_date),
                "status": t.status,
                "assigned_to_employee_id": str(t.assigned_to_employee_id) if t.assigned_to_employee_id else None,
                "assigned_to_name": emps.get(t.assigned_to_employee_id) if t.assigned_to_employee_id else None,
                "started_at": t.started_at.isoformat() if t.started_at else None,
                "completed_at": t.completed_at.isoformat() if t.completed_at else None,
                "notes": t.notes,
            }
            for t in tasks
        ]
    }


@router.post("/housekeeping/tasks", status_code=201)
async def create_hk_task(
    body: HkTaskCreateBody,
    current: CurrentUser = Depends(require_permission("housekeeping", "create")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    hotel = (await db.execute(select(Hotel).where(Hotel.id == current.hotel_id))).scalar_one()
    t = HousekeepingTask(
        hotel_id=hotel.id,
        room_id=body.room_id,
        task_type=body.task_type,
        priority=body.priority,
        business_date=hotel.business_date,
        status="PENDING",
        assigned_to_employee_id=body.assigned_to_employee_id,
        notes=body.notes,
        created_by=current.user.id,
    )
    db.add(t)
    await db.commit()
    return {"id": str(t.id)}


@router.post("/housekeeping/stayover-generate")
async def generate_stayover_tasks(
    current: CurrentUser = Depends(require_permission("housekeeping", "create")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Generate daily stayover-cleaning tasks for occupied rooms (FR-HK-003)."""
    hotel = (await db.execute(select(Hotel).where(Hotel.id == current.hotel_id))).scalar_one()
    occ_rooms = (
        await db.execute(
            select(Room).where(
                Room.hotel_id == hotel.id,
                Room.occupancy_status == "OCCUPIED",
                Room.dnd_flag.is_(False),
            )
        )
    ).scalars().all()
    created = 0
    for r in occ_rooms:
        exists = (
            await db.execute(
                select(HousekeepingTask).where(
                    HousekeepingTask.room_id == r.id,
                    HousekeepingTask.business_date == hotel.business_date,
                    HousekeepingTask.task_type == "STAYOVER",
                )
            )
        ).scalar_one_or_none()
        if not exists:
            db.add(HousekeepingTask(hotel_id=hotel.id, room_id=r.id, task_type="STAYOVER", priority="NORMAL", business_date=hotel.business_date, status="PENDING"))
            created += 1
    await db.commit()
    return {"created": created}


@router.patch("/housekeeping/tasks/{task_id}")
async def update_hk_task(
    task_id: uuid.UUID,
    body: HkTaskActionBody,
    request: Request,
    current: CurrentUser = Depends(require_permission("housekeeping", "edit")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    task = (await db.execute(select(HousekeepingTask).where(HousekeepingTask.id == task_id, HousekeepingTask.hotel_id == current.hotel_id))).scalar_one_or_none()
    if not task:
        raise not_found_error("Housekeeping task not found.")
    room = (await db.execute(select(Room).where(Room.id == task.room_id))).scalar_one()

    now = datetime.now(timezone.utc)
    if body.action == "ASSIGN" and body.assigned_to_employee_id:
        # FR-STAFF-008: verify active employee in Housekeeping department
        emp = (
            await db.execute(
                select(Employee, Department)
                .join(Department, Employee.department_id == Department.id)
                .where(Employee.id == body.assigned_to_employee_id, Employee.hotel_id == current.hotel_id)
            )
        ).one_or_none()
        if not emp or emp[0].employment_status != "ACTIVE":
            raise business_rule_error("FR-STAFF-008", "Assigned staff must be an active employee.")
        task.assigned_to_employee_id = body.assigned_to_employee_id
        if emp[0].user_id:
            db.add(Notification(hotel_id=current.hotel_id, recipient_user_id=emp[0].user_id, category="HOUSEKEEPING", title_en=f"Cleaning task assigned: Room {room.room_number}", message_en=f"{task.task_type} cleaning assigned.", link_path="/housekeeping"))
    elif body.action == "START":
        task.status = "IN_PROGRESS"
        task.started_at = task.started_at or now
        room.housekeeping_status = "CLEANING"
    elif body.action == "PAUSE":
        task.status = "PAUSED"
    elif body.action == "COMPLETE":
        task.status = "COMPLETED"
        task.completed_at = now
        room.housekeeping_status = "CLEAN"
    elif body.action == "CANCEL":
        task.status = "CANCELLED"
    if body.notes:
        task.notes = body.notes

    await record_audit_log(db, hotel_id=current.hotel_id, actor_user_id=current.user.id, actor_username=current.user.username, action=f"HK_TASK_{body.action}", entity_type="HOUSEKEEPING_TASK", entity_id=str(task.id), request=request)
    await db.commit()
    return {"ok": True, "status": task.status, "room_housekeeping_status": room.housekeeping_status}


@router.post("/housekeeping/inspections", status_code=201)
async def inspect_room(
    body: HkInspectionBody,
    request: Request,
    current: CurrentUser = Depends(require_permission("housekeeping", "approve")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Supervisor inspection passing (INSPECTED) or failing (DIRTY + REWORK task) (AT-HK-02, AT-HK-03)."""
    task = (await db.execute(select(HousekeepingTask).where(HousekeepingTask.id == body.task_id, HousekeepingTask.hotel_id == current.hotel_id))).scalar_one_or_none()
    if not task:
        raise not_found_error("Housekeeping task not found.")
    room = (await db.execute(select(Room).where(Room.id == task.room_id))).scalar_one()
    hotel = (await db.execute(select(Hotel).where(Hotel.id == current.hotel_id))).scalar_one()

    insp = Inspection(hotel_id=hotel.id, task_id=task.id, room_id=room.id, inspector_user_id=current.user.id, result=body.result, notes=body.notes)
    db.add(insp)
    if body.result == "PASS":
        task.status = "INSPECTED"
        task.inspected_at = datetime.now(timezone.utc)
        task.inspected_by = current.user.id
        room.housekeeping_status = "INSPECTED"
    else:
        task.status = "FAILED"
        room.housekeeping_status = "DIRTY"
        db.add(HousekeepingTask(hotel_id=hotel.id, room_id=room.id, task_type="REWORK", priority="HIGH", business_date=hotel.business_date, status="PENDING", assigned_to_employee_id=task.assigned_to_employee_id, notes=f"Rework: {body.notes or 'Failed inspection'}"))

    await record_audit_log(db, hotel_id=hotel.id, actor_user_id=current.user.id, actor_username=current.user.username, action=f"HK_INSPECTION_{body.result}", entity_type="ROOM", entity_id=str(room.id), reason=body.notes, request=request)
    await db.commit()
    return {"ok": True, "room_housekeeping_status": room.housekeeping_status}


@router.post("/housekeeping/rooms/{room_id}/flags")
async def update_room_dnd_flags(
    room_id: uuid.UUID,
    body: DndFlagsBody,
    current: CurrentUser = Depends(require_permission("housekeeping", "edit")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    room = (await db.execute(select(Room).where(Room.id == room_id, Room.hotel_id == current.hotel_id))).scalar_one_or_none()
    if not room:
        raise not_found_error("Room not found.")
    room.dnd_flag = body.dnd_flag
    room.refused_service_flag = body.refused_service_flag
    await db.commit()
    return {"ok": True}


@router.get("/housekeeping/lost-found")
async def list_lost_found(
    current: CurrentUser = Depends(require_permission("housekeeping", "view")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    rows = (await db.execute(select(LostFoundItem).where(LostFoundItem.hotel_id == current.hotel_id).order_by(LostFoundItem.found_date.desc()))).scalars().all()
    rooms = {r.id: r.room_number for r in (await db.execute(select(Room).where(Room.hotel_id == current.hotel_id))).scalars().all()}
    return {
        "items": [
            {
                "id": str(i.id),
                "room_number": rooms.get(i.room_id) if i.room_id else None,
                "found_date": str(i.found_date),
                "finder_name": i.finder_name,
                "description": i.description,
                "storage_location": i.storage_location,
                "status": i.status,
            }
            for i in rows
        ]
    }


@router.post("/housekeeping/lost-found", status_code=201)
async def create_lost_found(
    body: LostFoundBody,
    current: CurrentUser = Depends(require_permission("housekeeping", "create")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    it = LostFoundItem(hotel_id=current.hotel_id, room_id=body.room_id, found_date=body.found_date, finder_name=body.finder_name, description=body.description, storage_location=body.storage_location, status="STORED")
    db.add(it)
    await db.commit()
    return {"id": str(it.id)}


@router.post("/housekeeping/damage-reports", status_code=201)
async def create_damage_report(
    body: DamageReportBody,
    request: Request,
    current: CurrentUser = Depends(require_permission("housekeeping", "create")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Record damage report and auto-create linked maintenance work order (FR-HK-009, AT-HK-04)."""
    room = (await db.execute(select(Room).where(Room.id == body.room_id, Room.hotel_id == current.hotel_id))).scalar_one_or_none()
    if not room:
        raise not_found_error("Room not found.")
    hotel = (await db.execute(select(Hotel).where(Hotel.id == current.hotel_id))).scalar_one()

    wo_id = None
    if body.create_work_order:
        wo_num = await next_document_number(db, hotel.id, "WO", hotel.business_date.year, "WO")
        wo = MaintenanceWorkOrder(hotel_id=hotel.id, work_order_number=wo_num, room_id=room.id, location=f"Room {room.room_number}", category="DAMAGE", priority="HIGH", status="OPEN", title=f"Damage Report: Room {room.room_number}", description=body.description, photo_file_id=body.photo_file_id)
        db.add(wo)
        await db.flush()
        wo_id = wo.id

    dr = DamageReport(hotel_id=hotel.id, room_id=room.id, reported_by=current.user.id, description=body.description, photo_file_id=body.photo_file_id, work_order_id=wo_id, estimated_charge=body.estimated_charge)
    db.add(dr)
    await record_audit_log(db, hotel_id=hotel.id, actor_user_id=current.user.id, actor_username=current.user.username, action="DAMAGE_REPORTED", entity_type="DAMAGE_REPORT", entity_id=str(dr.id), request=request)
    await db.commit()
    return {"id": str(dr.id), "work_order_id": str(wo_id) if wo_id else None}


@router.get("/maintenance/work-orders")
async def list_work_orders(
    current: CurrentUser = Depends(require_permission("maintenance", "view")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    rows = (await db.execute(select(MaintenanceWorkOrder).where(MaintenanceWorkOrder.hotel_id == current.hotel_id).order_by(MaintenanceWorkOrder.created_at.desc()).limit(100))).scalars().all()
    return {
        "items": [
            {
                "id": str(w.id),
                "work_order_number": w.work_order_number,
                "room_id": str(w.room_id) if w.room_id else None,
                "location": w.location,
                "category": w.category,
                "priority": w.priority,
                "status": w.status,
                "title": w.title,
                "description": w.description,
                "contractor_name": w.contractor_name,
                "labour_cost": str(w.labour_cost),
                "contractor_cost": str(w.contractor_cost),
                "due_date": str(w.due_date) if w.due_date else None,
            }
            for w in rows
        ]
    }


@router.post("/maintenance/work-orders", status_code=201)
async def create_work_order(
    body: WorkOrderCreateBody,
    request: Request,
    current: CurrentUser = Depends(require_permission("maintenance", "create")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    hotel = (await db.execute(select(Hotel).where(Hotel.id == current.hotel_id))).scalar_one()
    wo_num = await next_document_number(db, hotel.id, "WO", hotel.business_date.year, "WO")
    wo = MaintenanceWorkOrder(
        hotel_id=hotel.id,
        work_order_number=wo_num,
        room_id=body.room_id,
        equipment_id=body.equipment_id,
        location=body.location,
        category=body.category,
        priority=body.priority,
        status="OPEN",
        title=body.title,
        description=body.description,
        due_date=body.due_date,
        created_by=current.user.id,
    )
    db.add(wo)
    if body.priority in ("CRITICAL", "HIGH"):
        db.add(Notification(hotel_id=hotel.id, recipient_role_code="MAINT", category="MAINTENANCE", severity="WARNING", title_en=f"{body.priority} Work Order: {body.title}", message_en=f"Location: {body.location}", link_path="/maintenance"))
    await record_audit_log(db, hotel_id=hotel.id, actor_user_id=current.user.id, actor_username=current.user.username, action="WORK_ORDER_CREATED", entity_type="WORK_ORDER", entity_id=str(wo.id), request=request)
    await db.commit()
    return {"id": str(wo.id), "work_order_number": wo_num}


@router.patch("/maintenance/work-orders/{wo_id}")
async def update_work_order(
    wo_id: uuid.UUID,
    body: WorkOrderUpdateBody,
    request: Request,
    current: CurrentUser = Depends(require_permission("maintenance", "edit")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Update work order; VERIFIED releases any linked room block & sets room Dirty (FR-MNT-007, AT-MNT-03)."""
    wo = (await db.execute(select(MaintenanceWorkOrder).where(MaintenanceWorkOrder.id == wo_id, MaintenanceWorkOrder.hotel_id == current.hotel_id))).scalar_one_or_none()
    if not wo:
        raise not_found_error("Work order not found.")
    now = datetime.now(timezone.utc)
    if body.assigned_to_employee_id is not None:
        wo.assigned_to_employee_id = body.assigned_to_employee_id
        if wo.status == "OPEN":
            wo.status = "ASSIGNED"
    if body.contractor_name is not None:
        wo.contractor_name = body.contractor_name
    if body.labour_cost is not None:
        wo.labour_cost = body.labour_cost
    if body.contractor_cost is not None:
        wo.contractor_cost = body.contractor_cost
    if body.completion_notes is not None:
        wo.completion_notes = body.completion_notes

    if body.status:
        if body.status == "IN_PROGRESS" and not wo.started_at:
            wo.started_at = now
        elif body.status == "COMPLETED":
            wo.completed_at = now
        elif body.status == "VERIFIED":
            if wo.priority in ("HIGH", "CRITICAL") and not (wo.completion_notes or body.completion_notes):
                raise business_rule_error("FR-MNT-012", "High/Critical work orders require completion notes before verification.")
            wo.verified_at = now
            wo.verified_by = current.user.id
            # Release linked room blocks & return room to Dirty for cleaning (AT-MNT-03)
            blocks = (await db.execute(select(RoomBlock).where(RoomBlock.work_order_id == wo.id, RoomBlock.status == "ACTIVE"))).scalars().all()
            for blk in blocks:
                blk.status = "RELEASED"
                rm = (await db.execute(select(Room).where(Room.id == blk.room_id))).scalar_one()
                rm.inventory_status = "ACTIVE"
                rm.housekeeping_status = "DIRTY"
                cur = blk.start_date
                while cur < blk.end_date:
                    inv = (await db.execute(select(RoomTypeInventory).where(RoomTypeInventory.room_type_id == rm.room_type_id, RoomTypeInventory.night == cur).with_for_update())).scalar_one_or_none()
                    if inv:
                        inv.sellable += 1
                    cur += timedelta(days=1)
        wo.status = body.status

    await record_audit_log(db, hotel_id=current.hotel_id, actor_user_id=current.user.id, actor_username=current.user.username, action="WORK_ORDER_UPDATED", entity_type="WORK_ORDER", entity_id=str(wo.id), changes={"status": wo.status}, request=request)
    await db.commit()
    return {"ok": True, "status": wo.status}


@router.post("/maintenance/work-orders/{wo_id}/parts", status_code=201)
async def issue_work_order_part(
    wo_id: uuid.UUID,
    body: WorkOrderPartBody,
    request: Request,
    current: CurrentUser = Depends(require_permission("maintenance", "edit")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Issue spare parts from inventory at current weighted average cost (FR-MNT-011, BR-035)."""
    wo = (await db.execute(select(MaintenanceWorkOrder).where(MaintenanceWorkOrder.id == wo_id, MaintenanceWorkOrder.hotel_id == current.hotel_id))).scalar_one_or_none()
    if not wo:
        raise not_found_error("Work order not found.")
    item = (await db.execute(select(InventoryItem).where(InventoryItem.id == body.item_id, InventoryItem.hotel_id == current.hotel_id).with_for_update())).scalar_one_or_none()
    if not item:
        raise not_found_error("Inventory item not found.")
    if not item.allow_negative and item.qty_on_hand < body.quantity:
        raise business_rule_error("BR-023", f"Insufficient stock for {item.name_en} ({item.qty_on_hand} available).")

    item.qty_on_hand -= body.quantity
    tot_cost = (body.quantity * item.avg_unit_cost).quantize(Decimal("0.01"))
    tx = InventoryTransaction(
        hotel_id=current.hotel_id, item_id=item.id, tx_type="ISSUE",
        quantity=-body.quantity, unit_cost=item.avg_unit_cost, total_cost=tot_cost,
        balance_after=item.qty_on_hand, avg_cost_after=item.avg_unit_cost,
        location=item.storage_location, department="MAINTENANCE",
        source_ref=wo.work_order_number, reason="Work order spare part", created_by=current.user.id,
    )
    db.add(tx)
    await db.flush()
    part = WorkOrderPart(work_order_id=wo.id, item_id=item.id, quantity=body.quantity, unit_cost=item.avg_unit_cost, total_cost=tot_cost, inventory_tx_id=tx.id)
    db.add(part)
    if item.qty_on_hand <= item.reorder_level:
        db.add(Notification(hotel_id=current.hotel_id, recipient_role_code="INVOFF", category="INVENTORY", severity="WARNING", title_en=f"Low Stock: {item.name_en}", message_en=f"{item.qty_on_hand} {item.unit_code} remaining (reorder level {item.reorder_level}).", link_path="/inventory"))
    await db.commit()
    return {"id": str(part.id), "total_cost": str(tot_cost)}


@router.get("/maintenance/equipment")
async def list_equipment(
    current: CurrentUser = Depends(require_permission("maintenance", "view")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    rows = (await db.execute(select(Equipment).where(Equipment.hotel_id == current.hotel_id))).scalars().all()
    scheds = (await db.execute(select(PreventiveSchedule).where(PreventiveSchedule.hotel_id == current.hotel_id))).scalars().all()
    return {
        "items": [{"id": str(e.id), "asset_tag": e.asset_tag, "name": e.name, "equipment_type": e.equipment_type, "location": e.location, "warranty_until": str(e.warranty_until) if e.warranty_until else None} for e in rows],
        "schedules": [{"id": str(s.id), "title": s.title, "frequency_days": s.frequency_days, "next_due_date": str(s.next_due_date), "priority": s.priority} for s in scheds],
    }


@router.post("/maintenance/equipment", status_code=201)
async def create_equipment(
    body: EquipmentCreateBody,
    current: CurrentUser = Depends(require_permission("maintenance", "create")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    eq = Equipment(hotel_id=current.hotel_id, asset_tag=body.asset_tag.upper(), name=body.name, equipment_type=body.equipment_type, room_id=body.room_id, location=body.location, supplier_name=body.supplier_name, warranty_until=body.warranty_until, service_interval_days=body.service_interval_days)
    db.add(eq)
    await db.commit()
    return {"id": str(eq.id)}
