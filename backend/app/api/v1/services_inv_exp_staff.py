from __future__ import annotations

import uuid
from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Any

from fastapi import APIRouter, Depends, Header, Request, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import CurrentUser, require_permission
from app.core.exceptions import business_rule_error, conflict_error, forbidden_error, not_found_error
from app.models.auth import Department, Employee, Hotel, Position, StaffShift
from app.models.base import ApprovalRequest, HotelSetting
from app.models.billing import ChargeTax, Folio, FolioCharge, TaxDefinition
from app.models.operations import (
    Expense,
    ExpenseCategory,
    GoodsReceipt,
    InventoryCategory,
    InventoryItem,
    InventoryTransaction,
    Notification,
    PurchaseOrder,
    PurchaseOrderLine,
    PurchaseRequest,
    ServiceOrder,
    ServiceOrderLine,
    ServiceOutlet,
    ServiceProduct,
    StockCount,
    Supplier,
    UnitOfMeasure,
)
from app.services.common import (
    check_idempotency,
    next_document_number,
    post_journal_entry,
    record_audit_log,
    save_idempotency,
)
from app.services.engines import TaxSpec, calculate_line_taxes, compute_weighted_average_cost, round_currency

router = APIRouter(tags=["services_inv_exp_staff"])


# --- SERVICES (Module 9) ---
class ServiceOutletToggleBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    is_enabled: bool


class ServiceProductCreateBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    outlet_id: uuid.UUID
    code: str = Field(min_length=2, max_length=30)
    name_en: str = Field(min_length=2, max_length=160)
    name_km: str | None = None
    unit: str = "UNIT"
    price: Decimal = Field(ge=0)
    tax_category: str = "F&B"


class ServiceOrderLineInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    product_id: uuid.UUID
    quantity: Decimal = Field(gt=0)


class ServiceOrderCreateBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    outlet_id: uuid.UUID
    folio_id: uuid.UUID | None = None
    room_id: uuid.UUID | None = None
    customer_name: str | None = None
    lines: list[ServiceOrderLineInput] = Field(min_length=1)
    post_immediately: bool = True
    notes: str | None = None


@router.get("/services/outlets")
async def list_service_outlets(
    current: CurrentUser = Depends(require_permission("services", "view")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    outlets = (await db.execute(select(ServiceOutlet).where(ServiceOutlet.hotel_id == current.hotel_id).order_by(ServiceOutlet.code))).scalars().all()
    products = (await db.execute(select(ServiceProduct).where(ServiceProduct.hotel_id == current.hotel_id, ServiceProduct.is_active.is_(True)))).scalars().all()
    enabled_ids = {o.id for o in outlets if o.is_enabled}
    return {
        "outlets": [
            {"id": str(o.id), "code": o.code, "outlet_type": o.outlet_type, "name_en": o.name_en, "name_km": o.name_km, "is_enabled": o.is_enabled}
            for o in outlets
        ],
        "products": [
            {
                "id": str(p.id),
                "outlet_id": str(p.outlet_id),
                "code": p.code,
                "name_en": p.name_en,
                "name_km": p.name_km,
                "unit": p.unit,
                "price": str(p.price),
                "tax_category": p.tax_category,
            }
            for p in products
            if p.outlet_id in enabled_ids  # AT-SVC-02: disabled outlet products hidden
        ],
    }


@router.patch("/services/outlets/{outlet_id}")
async def toggle_service_outlet(
    outlet_id: uuid.UUID,
    body: ServiceOutletToggleBody,
    current: CurrentUser = Depends(require_permission("services", "edit")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    outlet = (await db.execute(select(ServiceOutlet).where(ServiceOutlet.id == outlet_id, ServiceOutlet.hotel_id == current.hotel_id))).scalar_one_or_none()
    if not outlet:
        raise not_found_error("Outlet not found.")
    outlet.is_enabled = body.is_enabled
    await db.commit()
    return {"ok": True, "is_enabled": outlet.is_enabled}


@router.post("/services/products", status_code=201)
async def create_service_product(
    body: ServiceProductCreateBody,
    current: CurrentUser = Depends(require_permission("services", "create")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    p = ServiceProduct(hotel_id=current.hotel_id, outlet_id=body.outlet_id, code=body.code.upper(), name_en=body.name_en, name_km=body.name_km, unit=body.unit, price=body.price, tax_category=body.tax_category)
    db.add(p)
    await db.commit()
    return {"id": str(p.id), "code": p.code}


@router.get("/services/orders")
async def list_service_orders(
    current: CurrentUser = Depends(require_permission("services", "view")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    orders = (await db.execute(select(ServiceOrder).where(ServiceOrder.hotel_id == current.hotel_id).order_by(ServiceOrder.created_at.desc()).limit(100))).scalars().all()
    outlets = {o.id: o.name_en for o in (await db.execute(select(ServiceOutlet).where(ServiceOutlet.hotel_id == current.hotel_id))).scalars().all()}
    return {
        "items": [
            {
                "id": str(o.id),
                "order_number": o.order_number,
                "outlet_id": str(o.outlet_id),
                "outlet_name": outlets.get(o.outlet_id, ""),
                "folio_id": str(o.folio_id) if o.folio_id else None,
                "customer_name": o.customer_name,
                "business_date": str(o.business_date),
                "status": o.status,
                "total_net": str(o.total_net),
                "lines": [{"description": l.description, "quantity": str(l.quantity), "unit_price": str(l.unit_price), "line_total": str(l.line_total)} for l in o.lines],
            }
            for o in orders
        ]
    }


@router.post("/services/orders", status_code=201)
async def create_service_order(
    body: ServiceOrderCreateBody,
    request: Request,
    response: Response,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    current: CurrentUser = Depends(require_permission("services", "create")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Create service order & post charges to open folio with outlet scope enforcement (BR-036, AT-SVC-01..03)."""
    payload_dict = body.model_dump(mode="json")
    replay = await check_idempotency(db, key=idempotency_key, method="POST", path="/api/v1/services/orders", payload=payload_dict)
    if replay:
        response.status_code = replay[0]
        return replay[1]

    outlet = (await db.execute(select(ServiceOutlet).where(ServiceOutlet.id == body.outlet_id, ServiceOutlet.hotel_id == current.hotel_id))).scalar_one_or_none()
    if not outlet or not outlet.is_enabled:
        raise business_rule_error("BR-036", "Service outlet is not found or disabled.")

    if current.scope_for("services") == "outlet" and current.user.assigned_outlet_ids:
        if str(outlet.id) not in current.user.assigned_outlet_ids and outlet.code not in current.user.assigned_outlet_ids:
            raise forbidden_error("You are restricted to posting only for your assigned outlet(s).")

    hotel = (await db.execute(select(Hotel).where(Hotel.id == current.hotel_id))).scalar_one()
    folio = None
    if body.folio_id:
        folio = (await db.execute(select(Folio).where(Folio.id == body.folio_id, Folio.hotel_id == hotel.id))).scalar_one_or_none()
        if not folio or folio.status != "OPEN":
            raise business_rule_error("BR-036", "Target folio must be open.")

    order_num = await next_document_number(db, hotel.id, "SVC", hotel.business_date.year, "SVC")
    order = ServiceOrder(hotel_id=hotel.id, order_number=order_num, outlet_id=outlet.id, folio_id=body.folio_id, room_id=body.room_id, customer_name=body.customer_name, business_date=hotel.business_date, status="POSTED" if (body.post_immediately and folio) else "OPEN", notes=body.notes)
    db.add(order)
    await db.flush()

    tax_defs = (await db.execute(select(TaxDefinition).where(TaxDefinition.hotel_id == hotel.id, TaxDefinition.is_active.is_(True)))).scalars().all()
    specs = [TaxSpec(t.code, t.name_en, t.rate, t.is_inclusive, tuple(t.applies_to), t.calc_order, tuple(t.compound_on), t.effective_from, t.effective_to, t.version) for t in tax_defs]

    total_net = Decimal("0.00")
    for li in body.lines:
        prod = (await db.execute(select(ServiceProduct).where(ServiceProduct.id == li.product_id, ServiceProduct.outlet_id == outlet.id, ServiceProduct.is_active.is_(True)))).scalar_one_or_none()
        if not prod:
            raise not_found_error("Service product not found in this outlet.")
        line_net = round_currency(li.quantity * prod.price, hotel.base_currency)
        total_net += line_net
        ol = ServiceOrderLine(order_id=order.id, product_id=prod.id, description=prod.name_en, quantity=li.quantity, unit_price=prod.price, line_total=line_net)
        db.add(ol)
        await db.flush()

        if body.post_immediately and folio:
            taxes = calculate_line_taxes(line_net, prod.tax_category, hotel.business_date, specs, hotel.base_currency)
            tax_tot = sum((t.tax_amount for t in taxes if not t.is_inclusive), Decimal("0.00"))
            gross_tot = line_net + tax_tot
            chg = FolioCharge(
                hotel_id=hotel.id, folio_id=folio.id, charge_code=prod.code, category=prod.tax_category,
                description=f"{outlet.name_en}: {prod.name_en}", business_date=hotel.business_date,
                quantity=li.quantity, unit_price=prod.price, discount_amount=Decimal("0.00"),
                net_amount=line_net, tax_amount=tax_tot, gross_amount=gross_tot,
                source_type="SERVICE_ORDER", source_id=order.id, created_by=current.user.id,
            )
            db.add(chg)
            await db.flush()
            for tx in taxes:
                td = next(t for t in tax_defs if t.code == tx.tax_code)
                db.add(ChargeTax(charge_id=chg.id, tax_definition_id=td.id, tax_code=tx.tax_code, tax_name=tx.tax_name, rate=tx.rate, definition_version=tx.definition_version, is_inclusive=tx.is_inclusive, base_amount=tx.base_amount, tax_amount=tx.tax_amount))
            ol.posted_charge_id = chg.id
            if gross_tot > 0:
                await post_journal_entry(
                    db, hotel_id=hotel.id, business_date=hotel.business_date, source_type="SERVICE_ORDER", source_id=chg.id,
                    description=chg.description,
                    lines=[
                        ("1100", "Guest Ledger Receivable", gross_tot, Decimal("0.00"), order_num),
                        ("4100", "Service & F&B Revenue", Decimal("0.00"), line_net, prod.code),
                        *[("2110", tx.tax_name, Decimal("0.00"), tx.tax_amount, tx.tax_code) for tx in taxes if tx.tax_amount > 0],
                    ],
                )

    order.total_net = total_net
    await record_audit_log(db, hotel_id=hotel.id, actor_user_id=current.user.id, actor_username=current.user.username, action="SERVICE_ORDER_CREATED", entity_type="SERVICE_ORDER", entity_id=str(order.id), changes={"order_number": order_num, "total_net": str(total_net)}, request=request)
    resp = {"id": str(order.id), "order_number": order_num, "status": order.status, "total_net": str(total_net)}
    await save_idempotency(db, hotel_id=hotel.id, user_id=current.user.id, key=idempotency_key, method="POST", path="/api/v1/services/orders", payload=payload_dict, status_code=201, response_body=resp)
    await db.commit()
    return resp


# --- INVENTORY & PURCHASING (Module 10) ---
class InventoryItemCreateBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    category_id: uuid.UUID
    sku: str = Field(min_length=2, max_length=40)
    barcode: str | None = None
    name_en: str = Field(min_length=2, max_length=160)
    name_km: str | None = None
    unit_code: str = "PCS"
    storage_location: str = "MAIN_STORE"
    reorder_level: Decimal = Field(default=Decimal("10"), ge=0)
    initial_qty: Decimal = Field(default=Decimal("0"), ge=0)
    initial_unit_cost: Decimal = Field(default=Decimal("0"), ge=0)


class StockIssueBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    item_id: uuid.UUID
    quantity: Decimal = Field(gt=0)
    department: str = "HOUSEKEEPING"
    reason: str = "Department issue"


class StockAdjustmentBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    item_id: uuid.UUID
    delta_quantity: Decimal
    reason: str = Field(min_length=2)


class PoLineInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    item_id: uuid.UUID
    ordered_qty: Decimal = Field(gt=0)
    unit_cost: Decimal = Field(ge=0)


class PurchaseOrderCreateBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    supplier_id: uuid.UUID
    expected_date: date | None = None
    lines: list[PoLineInput] = Field(min_length=1)


class GoodsReceiptBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    purchase_order_id: uuid.UUID | None = None
    lines: list[dict[str, Any]] = Field(min_length=1)
    allow_over_receipt: bool = False
    notes: str | None = None


@router.get("/inventory/items")
async def list_inventory(
    q: str | None = None,
    current: CurrentUser = Depends(require_permission("inventory", "view")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    stmt = select(InventoryItem).where(InventoryItem.hotel_id == current.hotel_id, InventoryItem.is_active.is_(True))
    if q and q.strip():
        t = f"%{q.strip()}%"
        stmt = stmt.where((InventoryItem.sku.ilike(t)) | (InventoryItem.barcode.ilike(t)) | (InventoryItem.name_en.ilike(t)))
    items = (await db.execute(stmt.order_by(InventoryItem.sku))).scalars().all()
    cats = (await db.execute(select(InventoryCategory).where(InventoryCategory.hotel_id == current.hotel_id))).scalars().all()
    suppliers = (await db.execute(select(Supplier).where(Supplier.hotel_id == current.hotel_id))).scalars().all()
    pos = (await db.execute(select(PurchaseOrder).where(PurchaseOrder.hotel_id == current.hotel_id).order_by(PurchaseOrder.created_at.desc()).limit(50))).scalars().all()
    txs = (await db.execute(select(InventoryTransaction).where(InventoryTransaction.hotel_id == current.hotel_id).order_by(InventoryTransaction.created_at.desc()).limit(60))).scalars().all()
    item_names = {it.id: it.name_en for it in items}

    return {
        "categories": [{"id": str(c.id), "code": c.code, "name_en": c.name_en} for c in cats],
        "suppliers": [{"id": str(s.id), "code": s.code, "name": s.name, "payment_terms": s.payment_terms} for s in suppliers],
        "items": [
            {
                "id": str(it.id),
                "category_id": str(it.category_id),
                "sku": it.sku,
                "barcode": it.barcode,
                "name_en": it.name_en,
                "name_km": it.name_km,
                "unit_code": it.unit_code,
                "storage_location": it.storage_location,
                "reorder_level": str(it.reorder_level),
                "qty_on_hand": str(it.qty_on_hand),
                "avg_unit_cost": str(it.avg_unit_cost),
                "valuation": f"{(it.qty_on_hand * it.avg_unit_cost):.2f}",
                "low_stock": it.qty_on_hand <= it.reorder_level,
            }
            for it in items
        ],
        "purchase_orders": [
            {
                "id": str(p.id),
                "po_number": p.po_number,
                "supplier_id": str(p.supplier_id),
                "status": p.status,
                "total_amount": str(p.total_amount),
                "lines": [{"item_id": str(l.item_id), "item_name": item_names.get(l.item_id, ""), "ordered_qty": str(l.ordered_qty), "received_qty": str(l.received_qty), "unit_cost": str(l.unit_cost)} for l in p.lines],
            }
            for p in pos
        ],
        "movements": [
            {
                "id": str(tx.id),
                "item_name": item_names.get(tx.item_id, ""),
                "tx_type": tx.tx_type,
                "quantity": str(tx.quantity),
                "unit_cost": str(tx.unit_cost),
                "total_cost": str(tx.total_cost),
                "balance_after": str(tx.balance_after),
                "department": tx.department,
                "source_ref": tx.source_ref,
                "created_at": tx.created_at.isoformat(),
            }
            for tx in txs
        ],
    }


@router.post("/inventory/items", status_code=201)
async def create_inventory_item(
    body: InventoryItemCreateBody,
    current: CurrentUser = Depends(require_permission("inventory", "create")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    it = InventoryItem(
        hotel_id=current.hotel_id, category_id=body.category_id, sku=body.sku.upper(),
        barcode=body.barcode, name_en=body.name_en, name_km=body.name_km,
        unit_code=body.unit_code, storage_location=body.storage_location,
        reorder_level=body.reorder_level, qty_on_hand=body.initial_qty, avg_unit_cost=body.initial_unit_cost,
    )
    db.add(it)
    await db.commit()
    return {"id": str(it.id), "sku": it.sku}


@router.post("/inventory/issues", status_code=201)
async def issue_stock(
    body: StockIssueBody,
    request: Request,
    current: CurrentUser = Depends(require_permission("inventory", "edit")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Issue stock at current weighted average cost & trigger reorder alert (AT-INV-01, AT-INV-03)."""
    it = (await db.execute(select(InventoryItem).where(InventoryItem.id == body.item_id, InventoryItem.hotel_id == current.hotel_id).with_for_update())).scalar_one_or_none()
    if not it:
        raise not_found_error("Item not found.")
    if not it.allow_negative and it.qty_on_hand < body.quantity:
        raise business_rule_error("BR-023", f"Insufficient stock ({it.qty_on_hand} {it.unit_code} available).")

    it.qty_on_hand -= body.quantity
    tot_cost = (body.quantity * it.avg_unit_cost).quantize(Decimal("0.01"))
    tx = InventoryTransaction(
        hotel_id=current.hotel_id, item_id=it.id, tx_type="ISSUE",
        quantity=-body.quantity, unit_cost=it.avg_unit_cost, total_cost=tot_cost,
        balance_after=it.qty_on_hand, avg_cost_after=it.avg_unit_cost,
        location=it.storage_location, department=body.department, reason=body.reason, created_by=current.user.id,
    )
    db.add(tx)
    low_alert = False
    if it.qty_on_hand <= it.reorder_level:
        low_alert = True
        db.add(Notification(hotel_id=current.hotel_id, recipient_role_code="INVOFF", category="INVENTORY", severity="WARNING", title_en=f"Low Stock Alert: {it.name_en}", message_en=f"Balance {it.qty_on_hand} <= Reorder level {it.reorder_level}.", link_path="/inventory"))
    await record_audit_log(db, hotel_id=current.hotel_id, actor_user_id=current.user.id, actor_username=current.user.username, action="STOCK_ISSUED", entity_type="INVENTORY_ITEM", entity_id=str(it.id), changes={"qty": str(body.quantity), "cost": str(tot_cost)}, request=request)
    await db.commit()
    return {"tx_id": str(tx.id), "balance_after": str(it.qty_on_hand), "issue_cost": str(tot_cost), "low_stock_alert": low_alert}


@router.post("/inventory/adjustments", status_code=201)
async def adjust_stock(
    body: StockAdjustmentBody,
    request: Request,
    current: CurrentUser = Depends(require_permission("inventory", "edit")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    it = (await db.execute(select(InventoryItem).where(InventoryItem.id == body.item_id, InventoryItem.hotel_id == current.hotel_id).with_for_update())).scalar_one_or_none()
    if not it:
        raise not_found_error("Item not found.")
    new_qty = it.qty_on_hand + body.delta_quantity
    if not it.allow_negative and new_qty < 0:
        raise business_rule_error("BR-023", "Negative stock is not permitted.")
    it.qty_on_hand = new_qty
    tx = InventoryTransaction(
        hotel_id=current.hotel_id, item_id=it.id, tx_type="ADJUSTMENT",
        quantity=body.delta_quantity, unit_cost=it.avg_unit_cost,
        total_cost=(abs(body.delta_quantity) * it.avg_unit_cost).quantize(Decimal("0.01")),
        balance_after=it.qty_on_hand, avg_cost_after=it.avg_unit_cost,
        location=it.storage_location, reason=body.reason, created_by=current.user.id,
    )
    db.add(tx)
    await record_audit_log(db, hotel_id=current.hotel_id, actor_user_id=current.user.id, actor_username=current.user.username, action="STOCK_ADJUSTED", entity_type="INVENTORY_ITEM", entity_id=str(it.id), changes={"delta": str(body.delta_quantity)}, reason=body.reason, request=request)
    await db.commit()
    return {"tx_id": str(tx.id), "balance_after": str(it.qty_on_hand)}


@router.post("/inventory/purchase-orders", status_code=201)
async def create_purchase_order(
    body: PurchaseOrderCreateBody,
    current: CurrentUser = Depends(require_permission("inventory", "create")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    hotel = (await db.execute(select(Hotel).where(Hotel.id == current.hotel_id))).scalar_one()
    po_num = await next_document_number(db, hotel.id, "PO", hotel.business_date.year, "PO")
    total = sum((l.ordered_qty * l.unit_cost for l in body.lines), Decimal("0.00")).quantize(Decimal("0.01"))
    po_status = "PENDING_APPROVAL" if total > Decimal("500.00") else "APPROVED"
    po = PurchaseOrder(hotel_id=hotel.id, po_number=po_num, supplier_id=body.supplier_id, status=po_status, total_amount=total, requested_by=current.user.id, expected_date=body.expected_date)
    db.add(po)
    await db.flush()
    for l in body.lines:
        db.add(PurchaseOrderLine(purchase_order_id=po.id, item_id=l.item_id, ordered_qty=l.ordered_qty, unit_cost=l.unit_cost))
    await db.commit()
    return {"id": str(po.id), "po_number": po_num, "status": po_status, "total_amount": str(total)}


@router.post("/inventory/purchase-orders/{po_id}/approve")
async def approve_purchase_order(
    po_id: uuid.UUID,
    current: CurrentUser = Depends(require_permission("inventory", "approve")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    po = (await db.execute(select(PurchaseOrder).where(PurchaseOrder.id == po_id, PurchaseOrder.hotel_id == current.hotel_id))).scalar_one_or_none()
    if not po:
        raise not_found_error("Purchase order not found.")
    if po.requested_by == current.user.id:
        raise business_rule_error("BR-037", "Cannot approve own purchase order.", "SELF_APPROVAL_NOT_ALLOWED")
    po.status = "APPROVED"
    po.approved_by = current.user.id
    await db.commit()
    return {"ok": True, "status": "APPROVED"}


@router.post("/inventory/receipts", status_code=201)
async def receive_goods(
    body: GoodsReceiptBody,
    request: Request,
    current: CurrentUser = Depends(require_permission("inventory", "create")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Receive goods updating WAC valuation and blocking over-receipt without approval (AT-INV-02, AT-INV-03)."""
    hotel = (await db.execute(select(Hotel).where(Hotel.id == current.hotel_id))).scalar_one()
    po = None
    if body.purchase_order_id:
        po = (await db.execute(select(PurchaseOrder).where(PurchaseOrder.id == body.purchase_order_id, PurchaseOrder.hotel_id == hotel.id).with_for_update())).scalar_one_or_none()
        if not po:
            raise not_found_error("Purchase order not found.")

    for ln in body.lines:
        item_id = uuid.UUID(str(ln["item_id"]))
        qty = Decimal(str(ln["quantity"]))
        unit_cost = Decimal(str(ln["unit_cost"]))
        if po:
            po_line = next((pl for pl in po.lines if pl.item_id == item_id), None)
            if not po_line:
                raise business_rule_error("BR-034", "Item does not belong to purchase order.")
            if po_line.received_qty + qty > po_line.ordered_qty and not (body.allow_over_receipt and current.can("inventory", "approve")):
                raise business_rule_error("BR-034", f"Over-receipt blocked: ordered {po_line.ordered_qty}, attempted {po_line.received_qty + qty}. Requires approval.", "OVER_RECEIPT_BLOCKED")
            po_line.received_qty += qty

        it = (await db.execute(select(InventoryItem).where(InventoryItem.id == item_id, InventoryItem.hotel_id == hotel.id).with_for_update())).scalar_one()
        new_wac = compute_weighted_average_cost(it.qty_on_hand, it.avg_unit_cost, qty, unit_cost)
        it.qty_on_hand += qty
        it.avg_unit_cost = new_wac
        db.add(
            InventoryTransaction(
                hotel_id=hotel.id, item_id=it.id, tx_type="RECEIPT",
                quantity=qty, unit_cost=unit_cost, total_cost=(qty * unit_cost).quantize(Decimal("0.01")),
                balance_after=it.qty_on_hand, avg_cost_after=new_wac,
                location=it.storage_location, source_ref=po.po_number if po else "DIRECT_RECEIPT",
                created_by=current.user.id,
            )
        )

    if po:
        po.status = "RECEIVED" if all(pl.received_qty >= pl.ordered_qty for pl in po.lines) else "PARTIAL"

    gr_num = await next_document_number(db, hotel.id, "GR", hotel.business_date.year, "GR")
    gr = GoodsReceipt(hotel_id=hotel.id, receipt_number=gr_num, purchase_order_id=body.purchase_order_id, lines_json=body.lines, notes=body.notes)
    db.add(gr)
    await record_audit_log(db, hotel_id=hotel.id, actor_user_id=current.user.id, actor_username=current.user.username, action="GOODS_RECEIVED", entity_type="GOODS_RECEIPT", entity_id=str(gr.id), changes={"receipt_number": gr_num}, request=request)
    await db.commit()
    return {"id": str(gr.id), "receipt_number": gr_num}


# --- EXPENSES (Module 11) ---
class ExpenseCreateBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    category_id: uuid.UUID
    expense_date: date
    description: str = Field(min_length=2)
    payee: str = Field(min_length=2, max_length=160)
    payment_method: str = "CASH"
    reference: str | None = None
    currency: str = Field(default="USD", min_length=3, max_length=3)
    amount: Decimal = Field(gt=0)
    attachment_file_id: uuid.UUID | None = None


class ExpenseRejectBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    reason: str = Field(min_length=2)


@router.get("/expenses")
async def list_expenses(
    current: CurrentUser = Depends(require_permission("expenses", "view")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    cats = (await db.execute(select(ExpenseCategory).where(ExpenseCategory.hotel_id == current.hotel_id))).scalars().all()
    cat_map = {c.id: c.name_en for c in cats}
    rows = (await db.execute(select(Expense).where(Expense.hotel_id == current.hotel_id).order_by(Expense.expense_date.desc()).limit(100))).scalars().all()
    return {
        "categories": [{"id": str(c.id), "code": c.code, "name_en": c.name_en, "name_km": c.name_km} for c in cats],
        "items": [
            {
                "id": str(e.id),
                "expense_number": e.expense_number,
                "category_id": str(e.category_id),
                "category_name": cat_map.get(e.category_id, ""),
                "expense_date": str(e.expense_date),
                "description": e.description,
                "payee": e.payee,
                "payment_method": e.payment_method,
                "reference": e.reference,
                "currency": e.currency,
                "amount": str(e.amount),
                "base_amount": str(e.base_amount),
                "status": e.status,
                "requested_by": str(e.requested_by),
                "approved_by": str(e.approved_by) if e.approved_by else None,
                "rejection_reason": e.rejection_reason,
                "attachment_file_id": str(e.attachment_file_id) if e.attachment_file_id else None,
            }
            for e in rows
        ],
    }


@router.post("/expenses", status_code=201)
async def create_expense(
    body: ExpenseCreateBody,
    request: Request,
    current: CurrentUser = Depends(require_permission("expenses", "create")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    hotel = (await db.execute(select(Hotel).where(Hotel.id == current.hotel_id))).scalar_one()
    if body.expense_date > hotel.business_date:
        raise business_rule_error("BR-033", "Expense date cannot be in the future.")

    base_amt = body.amount if body.currency.upper() == hotel.base_currency else round_currency(body.amount / Decimal("4100"), hotel.base_currency)
    exp_num = await next_document_number(db, hotel.id, "EXP", hotel.business_date.year, "EXP")

    # Role limit check (AT-EXP-01): expenses always enter SUBMITTED for different-user approval when above limit or requiring approval
    role_lim = current.limit_amount_for("expenses") or Decimal("0.00")
    needs_higher_approval = base_amt > role_lim

    exp = Expense(
        hotel_id=hotel.id, expense_number=exp_num, category_id=body.category_id,
        expense_date=body.expense_date, description=body.description, payee=body.payee,
        payment_method=body.payment_method, reference=body.reference,
        currency=body.currency.upper(), amount=body.amount,
        exchange_rate_value=Decimal("4100.000000") if body.currency.upper() == "KHR" else Decimal("1.000000"),
        base_amount=base_amt, attachment_file_id=body.attachment_file_id,
        status="SUBMITTED", requested_by=current.user.id,
    )
    db.add(exp)
    await db.flush()
    db.add(ApprovalRequest(hotel_id=hotel.id, approval_type="EXPENSE", entity_type="EXPENSE", entity_id=exp.id, requested_by=current.user.id, amount=base_amt, reason=body.description, status="PENDING"))
    await record_audit_log(db, hotel_id=hotel.id, actor_user_id=current.user.id, actor_username=current.user.username, action="EXPENSE_SUBMITTED", entity_type="EXPENSE", entity_id=str(exp.id), changes={"expense_number": exp_num, "base_amount": str(base_amt)}, request=request)
    await db.commit()
    return {"id": str(exp.id), "expense_number": exp_num, "status": "SUBMITTED", "requires_higher_approval": needs_higher_approval}


@router.post("/expenses/{expense_id}/approve")
async def approve_expense(
    expense_id: uuid.UUID,
    request: Request,
    current: CurrentUser = Depends(require_permission("expenses", "approve")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Approve expense enforcing Separation of Duties & role limits (BR-033, BR-037, AT-EXP-01, AT-EXP-02)."""
    exp = (await db.execute(select(Expense).where(Expense.id == expense_id, Expense.hotel_id == current.hotel_id).with_for_update())).scalar_one_or_none()
    if not exp:
        raise not_found_error("Expense not found.")
    if exp.requested_by == current.user.id:
        raise business_rule_error("BR-037", "Requester cannot approve their own expense.", "SELF_APPROVAL_NOT_ALLOWED")
    lim = current.limit_amount_for("expenses")
    if lim is not None and exp.base_amount > lim:
        raise business_rule_error("BR-033", f"Expense ({exp.base_amount} USD) exceeds your approval limit ({lim} USD).")

    exp.status = "APPROVED"
    exp.approved_by = current.user.id
    app = (await db.execute(select(ApprovalRequest).where(ApprovalRequest.entity_id == exp.id, ApprovalRequest.approval_type == "EXPENSE"))).scalar_one_or_none()
    if app:
        app.status = "APPROVED"
        app.approved_by = current.user.id
        app.decided_at = datetime.now(timezone.utc)

    hotel = (await db.execute(select(Hotel).where(Hotel.id == current.hotel_id))).scalar_one()
    await post_journal_entry(
        db, hotel_id=hotel.id, business_date=hotel.business_date, source_type="EXPENSE", source_id=exp.id,
        description=f"Approved Expense {exp.expense_number}: {exp.description}",
        lines=[
            ("5100", "Hotel Operating Expenses", exp.base_amount, Decimal("0.00"), exp.expense_number),
            ("1010", "Cash / Bank Settlement", Decimal("0.00"), exp.base_amount, exp.payee),
        ],
    )
    await record_audit_log(db, hotel_id=hotel.id, actor_user_id=current.user.id, actor_username=current.user.username, action="EXPENSE_APPROVED", entity_type="EXPENSE", entity_id=str(exp.id), request=request)
    await db.commit()
    return {"ok": True, "status": "APPROVED"}


@router.post("/expenses/{expense_id}/reject")
async def reject_expense(
    expense_id: uuid.UUID,
    body: ExpenseRejectBody,
    request: Request,
    current: CurrentUser = Depends(require_permission("expenses", "approve")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    exp = (await db.execute(select(Expense).where(Expense.id == expense_id, Expense.hotel_id == current.hotel_id))).scalar_one_or_none()
    if not exp:
        raise not_found_error("Expense not found.")
    exp.status = "REJECTED"
    exp.rejection_reason = body.reason
    await record_audit_log(db, hotel_id=current.hotel_id, actor_user_id=current.user.id, actor_username=current.user.username, action="EXPENSE_REJECTED", entity_type="EXPENSE", entity_id=str(exp.id), reason=body.reason, request=request)
    await db.commit()
    return {"ok": True, "status": "REJECTED"}


@router.post("/expenses/{expense_id}/reverse")
async def reverse_expense(
    expense_id: uuid.UUID,
    body: ExpenseRejectBody,
    request: Request,
    current: CurrentUser = Depends(require_permission("expenses", "approve")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    exp = (await db.execute(select(Expense).where(Expense.id == expense_id, Expense.hotel_id == current.hotel_id))).scalar_one_or_none()
    if not exp or exp.status != "APPROVED":
        raise conflict_error("CANNOT_REVERSE", "Only approved expenses can be reversed.")
    exp.status = "REVERSED"
    hotel = (await db.execute(select(Hotel).where(Hotel.id == current.hotel_id))).scalar_one()
    await post_journal_entry(
        db, hotel_id=hotel.id, business_date=hotel.business_date, source_type="EXPENSE_REVERSAL", source_id=exp.id,
        description=f"Reversal of Expense {exp.expense_number}: {body.reason}",
        lines=[
            ("1010", "Cash / Bank Settlement", exp.base_amount, Decimal("0.00"), exp.expense_number),
            ("5100", "Hotel Operating Expenses", Decimal("0.00"), exp.base_amount, body.reason),
        ],
    )
    await record_audit_log(db, hotel_id=hotel.id, actor_user_id=current.user.id, actor_username=current.user.username, action="EXPENSE_REVERSED", entity_type="EXPENSE", entity_id=str(exp.id), reason=body.reason, request=request)
    await db.commit()
    return {"ok": True, "status": "REVERSED"}


# --- STAFF & EMPLOYEES (Module 12) ---
class EmployeeCreateBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    employee_number: str = Field(min_length=2, max_length=30)
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    name_km: str | None = None
    phone: str | None = None
    email: str | None = None
    department_id: uuid.UUID
    position_id: uuid.UUID
    start_date: date
    user_id: uuid.UUID | None = None


class EmployeeStatusBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    employment_status: str = Field(pattern="^(ACTIVE|ON_LEAVE|SUSPENDED|RESIGNED|TERMINATED)$")
    effective_date: date


class StaffShiftBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    employee_id: uuid.UUID
    department_id: uuid.UUID
    shift_date: date
    start_time: str = Field(pattern="^[0-2][0-9]:[0-5][0-9]$")
    end_time: str = Field(pattern="^[0-2][0-9]:[0-5][0-9]$")
    notes: str | None = None


@router.get("/employees")
async def list_employees(
    current: CurrentUser = Depends(require_permission("staff", "view")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    depts = (await db.execute(select(Department).where(Department.hotel_id == current.hotel_id))).scalars().all()
    pos = (await db.execute(select(Position).where(Position.hotel_id == current.hotel_id))).scalars().all()
    emps = (await db.execute(select(Employee).where(Employee.hotel_id == current.hotel_id).order_by(Employee.employee_number))).scalars().all()
    shifts = (await db.execute(select(StaffShift).where(StaffShift.hotel_id == current.hotel_id).order_by(StaffShift.shift_date.desc()).limit(50))).scalars().all()

    dept_map = {d.id: d.name_en for d in depts}
    pos_map = {p.id: p.name_en for p in pos}
    emp_map = {e.id: f"{e.first_name} {e.last_name}" for e in emps}

    return {
        "departments": [{"id": str(d.id), "code": d.code, "name_en": d.name_en, "name_km": d.name_km} for d in depts],
        "positions": [{"id": str(p.id), "department_id": str(p.department_id), "code": p.code, "name_en": p.name_en} for p in pos],
        "items": [
            {
                "id": str(e.id),
                "employee_number": e.employee_number,
                "first_name": e.first_name,
                "last_name": e.last_name,
                "name_km": e.name_km,
                "phone": e.phone,
                "email": e.email,
                "department_id": str(e.department_id),
                "department_name": dept_map.get(e.department_id, ""),
                "position_id": str(e.position_id),
                "position_name": pos_map.get(e.position_id, ""),
                "start_date": str(e.start_date),
                "employment_status": e.employment_status,
                "user_id": str(e.user_id) if e.user_id else None,
            }
            for e in emps
        ],
        "shifts": [
            {
                "id": str(s.id),
                "employee_id": str(s.employee_id),
                "employee_name": emp_map.get(s.employee_id, ""),
                "department_name": dept_map.get(s.department_id, ""),
                "shift_date": str(s.shift_date),
                "start_time": s.start_time,
                "end_time": s.end_time,
                "notes": s.notes,
            }
            for s in shifts
        ],
    }


@router.post("/employees", status_code=201)
async def create_employee(
    body: EmployeeCreateBody,
    current: CurrentUser = Depends(require_permission("staff", "create")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    emp = Employee(
        hotel_id=current.hotel_id, employee_number=body.employee_number.upper(),
        first_name=body.first_name, last_name=body.last_name, name_km=body.name_km,
        phone=body.phone, email=body.email, department_id=body.department_id,
        position_id=body.position_id, start_date=body.start_date,
        status_effective_date=body.start_date, user_id=body.user_id,
    )
    db.add(emp)
    await db.commit()
    return {"id": str(emp.id), "employee_number": emp.employee_number}


@router.patch("/employees/{employee_id}/status")
async def update_employee_status(
    employee_id: uuid.UUID,
    body: EmployeeStatusBody,
    request: Request,
    current: CurrentUser = Depends(require_permission("staff", "edit")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Notify SYSADMIN when linked active user's employee becomes Resigned/Terminated (FR-STAFF-005, AT-STAFF-02)."""
    emp = (await db.execute(select(Employee).where(Employee.id == employee_id, Employee.hotel_id == current.hotel_id))).scalar_one_or_none()
    if not emp:
        raise not_found_error("Employee not found.")
    emp.employment_status = body.employment_status
    emp.status_effective_date = body.effective_date

    notified = False
    if body.employment_status in ("RESIGNED", "TERMINATED") and emp.user_id:
        notified = True
        db.add(
            Notification(
                hotel_id=current.hotel_id,
                recipient_role_code="SYSADMIN",
                category="SECURITY",
                severity="WARNING",
                title_en=f"Deactivate User for {body.employment_status} Employee: {emp.first_name} {emp.last_name}",
                message_en=f"Employee {emp.employee_number} is now {body.employment_status}; linked user account requires deactivation review.",
                link_path="/settings",
            )
        )
    await record_audit_log(db, hotel_id=current.hotel_id, actor_user_id=current.user.id, actor_username=current.user.username, action="EMPLOYEE_STATUS_CHANGED", entity_type="EMPLOYEE", entity_id=str(emp.id), changes={"status": body.employment_status}, request=request)
    await db.commit()
    return {"ok": True, "sysadmin_notified": notified}


@router.post("/employees/shifts", status_code=201)
async def create_staff_shift(
    body: StaffShiftBody,
    current: CurrentUser = Depends(require_permission("staff", "edit")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    sh = StaffShift(hotel_id=current.hotel_id, employee_id=body.employee_id, department_id=body.department_id, shift_date=body.shift_date, start_time=body.start_time, end_time=body.end_time, notes=body.notes)
    db.add(sh)
    await db.commit()
    return {"id": str(sh.id)}
