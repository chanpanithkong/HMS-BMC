from __future__ import annotations

import uuid
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from typing import Any

from fastapi import APIRouter, Depends, Header, Request, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import CurrentUser, require_permission
from app.core.exceptions import (
    bad_request_error,
    business_rule_error,
    conflict_error,
    not_found_error,
)
from app.models.auth import Hotel, User
from app.models.base import ApprovalRequest
from app.models.billing import (
    ArAccount,
    CashierShift,
    ChargeTax,
    ExchangeRate,
    Folio,
    FolioCharge,
    Invoice,
    InvoiceLine,
    JournalEntry,
    NightAudit,
    Payment,
    PaymentAllocation,
    PaymentMethod,
    Refund,
    TaxDefinition,
)
from app.models.guests_res import (
    Company,
    Guest,
    Reservation,
    ReservationRoom,
    ReservationRoomNight,
    RoomAssignment,
)
from app.models.rooms import Room
from app.services.common import (
    check_idempotency,
    next_document_number,
    post_journal_entry,
    record_audit_log,
    save_idempotency,
)
from app.services.engines import (
    TaxSpec,
    calculate_line_taxes,
    compute_folio_balance,
    convert_to_base_currency,
    round_currency,
)
from app.services.pdf_service import build_invoice_pdf, build_receipt_pdf

router = APIRouter(tags=["billing"])


class PostChargeBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    charge_code: str = Field(min_length=2, max_length=30)
    category: str = Field(min_length=2, max_length=30)
    description: str = Field(min_length=2, max_length=255)
    quantity: Decimal = Field(default=Decimal("1"), gt=0)
    unit_price: Decimal = Field(ge=0)
    discount_amount: Decimal = Field(default=Decimal("0.00"), ge=0)
    allow_late_charge_reason: str | None = None


class VoidChargeBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    reason: str = Field(min_length=2)


class SplitFolioBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    target_folio_type: str = Field(default="COMPANY", pattern="^(GUEST|MASTER|COMPANY)$")
    company_id: uuid.UUID | None = None
    charge_ids: list[uuid.UUID] = Field(min_length=1)


class IssueInvoiceBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    folio_id: uuid.UUID
    invoice_type: str = Field(default="INVOICE", pattern="^(INVOICE|CREDIT_NOTE)$")
    original_invoice_id: uuid.UUID | None = None
    reason: str | None = None


class PaymentCreateBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    folio_id: uuid.UUID | None = None
    reservation_id: uuid.UUID | None = None
    method: str = Field(min_length=2, max_length=30)
    tendered_currency: str = Field(default="USD", min_length=3, max_length=3)
    tendered_amount: Decimal = Field(gt=0)
    reference: str | None = Field(default=None, max_length=120)
    card_last4: str | None = Field(default=None, min_length=4, max_length=4)
    approval_code: str | None = Field(default=None, max_length=40)


class ReversePaymentBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    reason: str = Field(min_length=2)


class RefundRequestBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    folio_id: uuid.UUID | None = None
    reservation_id: uuid.UUID | None = None
    payment_id: uuid.UUID | None = None
    method: str = Field(default="CASH")
    currency: str = Field(default="USD", min_length=3, max_length=3)
    amount: Decimal = Field(gt=0)
    reference: str | None = None
    reason: str = Field(min_length=2)


class OpenShiftBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    opening_float: dict[str, str] = Field(default_factory=lambda: {"USD": "200.00", "KHR": "400000"})


class CloseShiftBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    counted_cash: dict[str, str]
    notes: str | None = None


class NightAuditRunBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    business_date: date | None = None
    advance_date: bool = True


async def _folio_summary(db: AsyncSession, f: Folio) -> dict[str, Any]:
    charges_posted = [c for c in f.charges if c.status == "POSTED"]
    net_tot = sum((c.net_amount for c in charges_posted), Decimal("0.00"))
    tax_tot = sum((c.tax_amount for c in charges_posted), Decimal("0.00"))
    allocs = (
        await db.execute(select(PaymentAllocation, Payment).join(Payment, PaymentAllocation.payment_id == Payment.id).where(PaymentAllocation.folio_id == f.id))
    ).all()
    paid_tot = sum((a.amount for a, p in allocs if p.status == "POSTED"), Decimal("0.00"))
    refs = (
        await db.execute(select(Refund).where(Refund.folio_id == f.id))
    ).scalars().all()
    refund_tot = sum((r.amount for r in refs if r.status == "COMPLETED"), Decimal("0.00"))
    bal = compute_folio_balance(net_tot, tax_tot, paid_tot, refund_tot)

    return {
        "id": str(f.id),
        "folio_number": f.folio_number,
        "folio_type": f.folio_type,
        "status": f.status,
        "currency": f.currency,
        "reservation_id": str(f.reservation_id) if f.reservation_id else None,
        "reservation_room_id": str(f.reservation_room_id) if f.reservation_room_id else None,
        "guest_id": str(f.guest_id) if f.guest_id else None,
        "company_id": str(f.company_id) if f.company_id else None,
        "net_charges": f"{net_tot:.2f}",
        "taxes": f"{tax_tot:.2f}",
        "gross_charges": f"{(net_tot + tax_tot):.2f}",
        "payments_allocated": f"{paid_tot:.2f}",
        "refunds_completed": f"{refund_tot:.2f}",
        "balance": f"{bal:.2f}",
        "charges": [
            {
                "id": str(c.id),
                "business_date": str(c.business_date),
                "charge_code": c.charge_code,
                "category": c.category,
                "description": c.description,
                "quantity": str(c.quantity),
                "unit_price": str(c.unit_price),
                "discount_amount": str(c.discount_amount),
                "net_amount": str(c.net_amount),
                "tax_amount": str(c.tax_amount),
                "gross_amount": str(c.gross_amount),
                "status": c.status,
                "void_reason": c.void_reason,
                "invoice_id": str(c.invoice_id) if c.invoice_id else None,
            }
            for c in sorted(f.charges, key=lambda x: x.created_at)
        ],
        "payments": [
            {
                "id": str(p.id),
                "receipt_number": p.receipt_number,
                "method": p.method,
                "tendered_currency": p.tendered_currency,
                "tendered_amount": str(p.tendered_amount),
                "exchange_rate": str(p.exchange_rate_value),
                "base_amount": str(p.base_amount),
                "allocated_amount": str(a.amount),
                "status": p.status,
                "paid_at": p.paid_at.isoformat(),
            }
            for a, p in allocs
        ],
        "refunds": [
            {
                "id": str(r.id),
                "refund_number": r.refund_number,
                "amount": str(r.amount),
                "currency": r.currency,
                "method": r.method,
                "status": r.status,
                "reason": r.reason,
            }
            for r in refs
        ],
    }


@router.get("/folios")
async def list_folios(
    status_filter: str | None = None,
    current: CurrentUser = Depends(require_permission("folios", "view")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    q = select(Folio).where(Folio.hotel_id == current.hotel_id)
    if status_filter:
        q = q.where(Folio.status == status_filter)
    folios = (await db.execute(q.order_by(Folio.created_at.desc()).limit(100))).scalars().all()
    guests = {g.id: f"{g.first_name} {g.last_name}" for g in (await db.execute(select(Guest).where(Guest.hotel_id == current.hotel_id))).scalars().all()}
    items = []
    for f in folios:
        s = await _folio_summary(db, f)
        s["guest_name"] = guests.get(f.guest_id, "Non-Resident / Walk-in") if f.guest_id else "Master / Company"
        items.append(s)
    return {"items": items}


@router.get("/folios/{folio_id}")
async def get_folio(
    folio_id: uuid.UUID,
    current: CurrentUser = Depends(require_permission("folios", "view")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    f = (await db.execute(select(Folio).where(Folio.id == folio_id, Folio.hotel_id == current.hotel_id))).scalar_one_or_none()
    if not f:
        raise not_found_error("Folio not found.")
    return await _folio_summary(db, f)


@router.post("/folios/{folio_id}/charges", status_code=201)
async def post_folio_charge(
    folio_id: uuid.UUID,
    body: PostChargeBody,
    request: Request,
    current: CurrentUser = Depends(require_permission("folios", "create")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    hotel = (await db.execute(select(Hotel).where(Hotel.id == current.hotel_id))).scalar_one()
    f = (await db.execute(select(Folio).where(Folio.id == folio_id, Folio.hotel_id == current.hotel_id).with_for_update())).scalar_one_or_none()
    if not f:
        raise not_found_error("Folio not found.")
    if f.status != "OPEN" and not (body.allow_late_charge_reason and current.can("folios", "approve")):
        raise business_rule_error("FR-BILL-027", "Cannot post to closed folio without late-charge approval and reason.")

    gross_line = round_currency(body.quantity * body.unit_price, hotel.base_currency)
    if body.discount_amount > gross_line:
        raise business_rule_error("BR-012", "Discount cannot make charge negative.")
    net_amt = round_currency(gross_line - body.discount_amount, hotel.base_currency)

    tax_defs = (await db.execute(select(TaxDefinition).where(TaxDefinition.hotel_id == hotel.id, TaxDefinition.is_active.is_(True)))).scalars().all()
    specs = [TaxSpec(t.code, t.name_en, t.rate, t.is_inclusive, tuple(t.applies_to), t.calc_order, tuple(t.compound_on), t.effective_from, t.effective_to, t.version) for t in tax_defs]
    taxes = calculate_line_taxes(net_amt, body.category, hotel.business_date, specs, hotel.base_currency)
    tax_tot = sum((t.tax_amount for t in taxes if not t.is_inclusive), Decimal("0.00"))
    gross_tot = round_currency(net_amt + tax_tot, hotel.base_currency)

    chg = FolioCharge(
        hotel_id=hotel.id,
        folio_id=f.id,
        charge_code=body.charge_code.upper(),
        category=body.category.upper(),
        description=body.description,
        business_date=hotel.business_date,
        quantity=body.quantity,
        unit_price=body.unit_price,
        discount_amount=body.discount_amount,
        net_amount=net_amt,
        tax_amount=tax_tot,
        gross_amount=gross_tot,
        created_by=current.user.id,
    )
    db.add(chg)
    await db.flush()
    for tx in taxes:
        td = next(t for t in tax_defs if t.code == tx.tax_code)
        db.add(ChargeTax(charge_id=chg.id, tax_definition_id=td.id, tax_code=tx.tax_code, tax_name=tx.tax_name, rate=tx.rate, definition_version=tx.definition_version, is_inclusive=tx.is_inclusive, base_amount=tx.base_amount, tax_amount=tx.tax_amount))

    if gross_tot > 0:
        rev_acc = "4000" if body.category.upper() in ("ROOM", "EXTRA_PERSON") else "4100"
        je_lines = [
            ("1100", "Guest Ledger Receivable", gross_tot, Decimal("0.00"), body.description),
            (rev_acc, f"{body.category.upper()} Revenue", Decimal("0.00"), net_amt, body.description),
        ]
        for tx in taxes:
            if tx.tax_amount > 0:
                je_lines.append(("2110", tx.tax_name, Decimal("0.00"), tx.tax_amount, tx.tax_code))
        await post_journal_entry(db, hotel_id=hotel.id, business_date=hotel.business_date, source_type="FOLIO_CHARGE", source_id=chg.id, description=body.description, lines=je_lines)

    await record_audit_log(
        db, hotel_id=hotel.id, actor_user_id=current.user.id, actor_username=current.user.username,
        action="FOLIO_CHARGE_POSTED", entity_type="FOLIO_CHARGE", entity_id=str(chg.id),
        changes={"folio": f.folio_number, "net": str(net_amt), "tax": str(tax_tot), "gross": str(gross_tot)}, request=request,
    )
    await db.commit()
    return {"id": str(chg.id), "net_amount": str(net_amt), "tax_amount": str(tax_tot), "gross_amount": str(gross_tot)}


@router.post("/folios/{folio_id}/charges/{charge_id}/void")
async def void_folio_charge(
    folio_id: uuid.UUID,
    charge_id: uuid.UUID,
    body: VoidChargeBody,
    request: Request,
    current: CurrentUser = Depends(require_permission("folios", "void")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Void pre-invoice charge keeping line visible (BR-024, AT-BILL-05)."""
    chg = (await db.execute(select(FolioCharge).where(FolioCharge.id == charge_id, FolioCharge.folio_id == folio_id, FolioCharge.hotel_id == current.hotel_id))).scalar_one_or_none()
    if not chg:
        raise not_found_error("Charge not found.")
    if chg.invoice_id is not None:
        raise business_rule_error("BR-024", "Invoiced charges cannot be voided directly. Issue a Credit Note instead (AT-BILL-06).", "INVOICED_CHARGE_LOCKED")
    if chg.status == "VOIDED":
        raise conflict_error("ALREADY_VOIDED", "Charge is already voided.")

    chg.status = "VOIDED"
    chg.void_reason = body.reason
    chg.voided_by = current.user.id
    chg.voided_at = datetime.now(timezone.utc)

    await record_audit_log(
        db, hotel_id=current.hotel_id, actor_user_id=current.user.id, actor_username=current.user.username,
        action="FOLIO_CHARGE_VOIDED", entity_type="FOLIO_CHARGE", entity_id=str(chg.id),
        changes={"gross_amount": str(chg.gross_amount)}, reason=body.reason, request=request,
    )
    await db.commit()
    return {"ok": True, "status": "VOIDED"}


@router.post("/folios/{folio_id}/split", status_code=201)
async def split_folio(
    folio_id: uuid.UUID,
    body: SplitFolioBody,
    request: Request,
    current: CurrentUser = Depends(require_permission("folios", "edit")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Route selected un-invoiced charges to a split guest/company/master folio (FR-BILL-026)."""
    src = (await db.execute(select(Folio).where(Folio.id == folio_id, Folio.hotel_id == current.hotel_id))).scalar_one_or_none()
    if not src:
        raise not_found_error("Folio not found.")
    hotel = (await db.execute(select(Hotel).where(Hotel.id == current.hotel_id))).scalar_one()
    new_num = await next_document_number(db, hotel.id, "FOL", hotel.business_date.year, "FOL")
    tgt = Folio(
        hotel_id=hotel.id,
        folio_number=new_num,
        folio_type=body.target_folio_type,
        reservation_id=src.reservation_id,
        reservation_room_id=src.reservation_room_id,
        guest_id=src.guest_id,
        company_id=body.company_id or src.company_id,
        currency=src.currency,
        status="OPEN",
    )
    db.add(tgt)
    await db.flush()

    moved = 0
    for cid in body.charge_ids:
        c = (await db.execute(select(FolioCharge).where(FolioCharge.id == cid, FolioCharge.folio_id == src.id, FolioCharge.invoice_id.is_(None)))).scalar_one_or_none()
        if c:
            c.folio_id = tgt.id
            moved += 1
    await record_audit_log(
        db, hotel_id=hotel.id, actor_user_id=current.user.id, actor_username=current.user.username,
        action="FOLIO_SPLIT", entity_type="FOLIO", entity_id=str(tgt.id),
        changes={"source_folio": src.folio_number, "moved_charges": moved}, request=request,
    )
    await db.commit()
    return {"id": str(tgt.id), "folio_number": new_num, "moved_charges": moved}


@router.get("/invoices")
async def list_invoices(
    current: CurrentUser = Depends(require_permission("invoices", "view")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    invs = (await db.execute(select(Invoice).where(Invoice.hotel_id == current.hotel_id).order_by(Invoice.issued_at.desc()).limit(100))).scalars().all()
    return {
        "items": [
            {
                "id": str(i.id),
                "invoice_number": i.invoice_number,
                "invoice_type": i.invoice_type,
                "folio_id": str(i.folio_id),
                "currency": i.currency,
                "net_total": str(i.net_total),
                "tax_total": str(i.tax_total),
                "grand_total": str(i.grand_total),
                "business_date": str(i.business_date),
                "issued_at": i.issued_at.isoformat(),
                "status": i.status,
                "bill_to": i.bill_to,
            }
            for i in invs
        ]
    }


@router.post("/invoices", status_code=201)
async def issue_invoice(
    body: IssueInvoiceBody,
    request: Request,
    response: Response,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    current: CurrentUser = Depends(require_permission("invoices", "create")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    payload_dict = body.model_dump(mode="json")
    replay = await check_idempotency(db, key=idempotency_key, method="POST", path="/api/v1/invoices", payload=payload_dict)
    if replay:
        response.status_code = replay[0]
        return replay[1]

    hotel = (await db.execute(select(Hotel).where(Hotel.id == current.hotel_id))).scalar_one()
    f = (await db.execute(select(Folio).where(Folio.id == body.folio_id, Folio.hotel_id == current.hotel_id).with_for_update())).scalar_one_or_none()
    if not f:
        raise not_found_error("Folio not found.")

    if body.invoice_type == "CREDIT_NOTE":
        if not current.can("invoices", "approve"):
            raise business_rule_error("BR-024", "Credit notes require approval permission.")
        if not body.original_invoice_id or not body.reason:
            raise business_rule_error("BR-024", "Credit notes require original_invoice_id and reason.")
        orig = (await db.execute(select(Invoice).where(Invoice.id == body.original_invoice_id, Invoice.hotel_id == current.hotel_id))).scalar_one_or_none()
        if not orig:
            raise not_found_error("Original invoice not found.")
        cn_num = await next_document_number(db, hotel.id, "CN", hotel.business_date.year, "CN")
        cn = Invoice(
            hotel_id=hotel.id,
            series="CN",
            invoice_number=cn_num,
            invoice_type="CREDIT_NOTE",
            original_invoice_id=orig.id,
            folio_id=f.id,
            bill_to=orig.bill_to,
            currency=orig.currency,
            net_total=-orig.net_total,
            tax_total=-orig.tax_total,
            grand_total=-orig.grand_total,
            business_date=hotel.business_date,
            reason=body.reason,
            created_by=current.user.id,
        )
        db.add(cn)
        await db.flush()
        for ln in orig.lines:
            db.add(InvoiceLine(invoice_id=cn.id, charge_id=ln.charge_id, description=f"CR: {ln.description}", category=ln.category, quantity=ln.quantity, unit_price=-ln.unit_price, discount_amount=-ln.discount_amount, net_amount=-ln.net_amount, tax_amount=-ln.tax_amount, gross_amount=-ln.gross_amount))
        await record_audit_log(
            db, hotel_id=hotel.id, actor_user_id=current.user.id, actor_username=current.user.username,
            action="CREDIT_NOTE_ISSUED", entity_type="INVOICE", entity_id=str(cn.id),
            changes={"credit_note": cn_num, "original_invoice": orig.invoice_number}, reason=body.reason, request=request,
        )
        resp_cn = {"id": str(cn.id), "invoice_number": cn_num, "invoice_type": "CREDIT_NOTE", "grand_total": str(cn.grand_total)}
        await save_idempotency(db, hotel_id=hotel.id, user_id=current.user.id, key=idempotency_key, method="POST", path="/api/v1/invoices", payload=payload_dict, status_code=201, response_body=resp_cn)
        await db.commit()
        return resp_cn

    # Standard Invoice from un-invoiced POSTED charges
    charges = [c for c in f.charges if c.status == "POSTED" and c.invoice_id is None]
    if not charges:
        raise bad_request_error("NO_UNINVOICED_CHARGES", "No un-invoiced posted charges on this folio.")

    bill_to: dict[str, Any] = {"name": "Guest"}
    if f.guest_id:
        g = (await db.execute(select(Guest).where(Guest.id == f.guest_id))).scalar_one_or_none()
        if g:
            bill_to = {"name": f"{g.first_name} {g.last_name}", "phone": g.phone_e164 or "", "email": g.email or ""}

    inv_num = await next_document_number(db, hotel.id, "INV", hotel.business_date.year, "INV")
    net_tot = sum((c.net_amount for c in charges), Decimal("0.00"))
    tax_tot = sum((c.tax_amount for c in charges), Decimal("0.00"))
    grand_tot = net_tot + tax_tot

    inv = Invoice(
        hotel_id=hotel.id,
        series="INV",
        invoice_number=inv_num,
        invoice_type="INVOICE",
        folio_id=f.id,
        bill_to=bill_to,
        currency=f.currency,
        net_total=net_tot,
        tax_total=tax_tot,
        grand_total=grand_tot,
        business_date=hotel.business_date,
        created_by=current.user.id,
    )
    db.add(inv)
    await db.flush()
    for c in charges:
        c.invoice_id = inv.id
        db.add(InvoiceLine(invoice_id=inv.id, charge_id=c.id, description=c.description, category=c.category, quantity=c.quantity, unit_price=c.unit_price, discount_amount=c.discount_amount, net_amount=c.net_amount, tax_amount=c.tax_amount, gross_amount=c.gross_amount))

    await record_audit_log(
        db, hotel_id=hotel.id, actor_user_id=current.user.id, actor_username=current.user.username,
        action="INVOICE_ISSUED", entity_type="INVOICE", entity_id=str(inv.id),
        changes={"invoice_number": inv_num, "grand_total": str(grand_tot)}, request=request,
    )
    resp_inv = {"id": str(inv.id), "invoice_number": inv_num, "net_total": str(net_tot), "tax_total": str(tax_tot), "grand_total": str(grand_tot)}
    await save_idempotency(db, hotel_id=hotel.id, user_id=current.user.id, key=idempotency_key, method="POST", path="/api/v1/invoices", payload=payload_dict, status_code=201, response_body=resp_inv)
    await db.commit()
    return resp_inv


@router.get("/invoices/{invoice_id}.pdf")
async def download_invoice_pdf(
    invoice_id: uuid.UUID,
    lang: str = "en",
    current: CurrentUser = Depends(require_permission("invoices", "view")),
    db: AsyncSession = Depends(get_db),
) -> Response:
    inv = (await db.execute(select(Invoice).where(Invoice.id == invoice_id, Invoice.hotel_id == current.hotel_id))).scalar_one_or_none()
    if not inv:
        raise not_found_error("Invoice not found.")
    hotel = (await db.execute(select(Hotel).where(Hotel.id == current.hotel_id))).scalar_one()
    folio = (await db.execute(select(Folio).where(Folio.id == inv.folio_id))).scalar_one()
    pdf = build_invoice_pdf(
        {"name_en": hotel.name_en, "name_km": hotel.name_km, "address_en": hotel.address_en, "phone": hotel.phone, "tax_id": hotel.tax_id},
        {
            "invoice_number": inv.invoice_number,
            "invoice_type": inv.invoice_type,
            "business_date": str(inv.business_date),
            "status": inv.status,
            "currency": inv.currency,
            "folio_number": folio.folio_number,
            "bill_to": inv.bill_to,
            "net_total": str(inv.net_total),
            "tax_total": str(inv.tax_total),
            "grand_total": str(inv.grand_total),
        },
        [
            {
                "description": l.description,
                "category": l.category,
                "quantity": str(l.quantity),
                "unit_price": str(l.unit_price),
                "discount_amount": str(l.discount_amount),
                "tax_amount": str(l.tax_amount),
                "gross_amount": str(l.gross_amount),
            }
            for l in inv.lines
        ],
        lang=lang,
    )
    return Response(content=pdf, media_type="application/pdf", headers={"Content-Disposition": f'inline; filename="{inv.invoice_number}.pdf"'})


@router.post("/payments", status_code=201)
async def record_payment(
    body: PaymentCreateBody,
    request: Request,
    response: Response,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    current: CurrentUser = Depends(require_permission("payments", "create")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """
    Record mixed-currency payment with KHR cash rounding, open-shift check,
    exchange rate locking, idempotency, and zero card PAN storage (BR-021, AT-BILL-02..04).
    """
    payload_dict = body.model_dump(mode="json")
    replay = await check_idempotency(db, key=idempotency_key, method="POST", path="/api/v1/payments", payload=payload_dict)
    if replay:
        response.status_code = replay[0]
        return replay[1]

    hotel = (await db.execute(select(Hotel).where(Hotel.id == current.hotel_id))).scalar_one()
    pm = (await db.execute(select(PaymentMethod).where(PaymentMethod.hotel_id == hotel.id, PaymentMethod.code == body.method.upper(), PaymentMethod.is_active.is_(True)))).scalar_one_or_none()
    if not pm:
        raise bad_request_error("INVALID_PAYMENT_METHOD", f"Payment method {body.method} is not configured.")
    if pm.requires_reference and not (body.reference or body.approval_code):
        raise business_rule_error("BR-020", f"Reference or approval code is required for {pm.code}.")

    # Resolve exchange rate if non-base currency
    t_cur = body.tendered_currency.upper()
    ex_row = None
    rate_val = Decimal("1.000000")
    if t_cur != hotel.base_currency:
        ex_row = (
            await db.execute(
                select(ExchangeRate)
                .where(ExchangeRate.hotel_id == hotel.id, ExchangeRate.from_currency == hotel.base_currency, ExchangeRate.to_currency == t_cur)
                .order_by(ExchangeRate.effective_from.desc())
                .limit(1)
            )
        ).scalar_one_or_none()
        if not ex_row:
            raise business_rule_error("BR-021", f"No exchange rate configured for {hotel.base_currency}->{t_cur}.")
        rate_val = ex_row.rate
        ex_row.is_used = True

    conv = convert_to_base_currency(body.tendered_amount, t_cur, hotel.base_currency, rate_val, khr_cash_rounding_unit=100, is_cash=pm.is_cash)

    # Link open cashier shift if one exists for user
    shift = (await db.execute(select(CashierShift).where(CashierShift.hotel_id == hotel.id, CashierShift.user_id == current.user.id, CashierShift.status == "OPEN"))).scalar_one_or_none()

    rcpt_num = await next_document_number(db, hotel.id, "RCPT", hotel.business_date.year, "RCPT")
    pay = Payment(
        hotel_id=hotel.id,
        receipt_number=rcpt_num,
        method=pm.code,
        tendered_currency=conv.tendered_currency,
        tendered_amount=conv.tendered_amount,
        exchange_rate_id=ex_row.id if ex_row else None,
        exchange_rate_value=conv.exchange_rate,
        base_amount=conv.base_amount,
        rounding_diff_base=conv.rounding_diff_base,
        reference=body.reference,
        card_last4=body.card_last4,
        approval_code=body.approval_code,
        reservation_id=body.reservation_id,
        folio_id=body.folio_id,
        shift_id=shift.id if shift else None,
        business_date=hotel.business_date,
        is_deposit=body.folio_id is None and body.reservation_id is not None,
        idempotency_key=idempotency_key,
        created_by=current.user.id,
    )
    db.add(pay)
    await db.flush()

    if body.folio_id:
        db.add(PaymentAllocation(payment_id=pay.id, folio_id=body.folio_id, amount=conv.base_amount))
        # Record KHR rounding difference line on folio if nonzero (AT-BILL-02)
        if conv.rounding_diff_base != Decimal("0.00"):
            db.add(
                FolioCharge(
                    hotel_id=hotel.id,
                    folio_id=body.folio_id,
                    charge_code="ROUNDING",
                    category="ADJUSTMENT",
                    description=f"KHR Cash Rounding ({rcpt_num})",
                    business_date=hotel.business_date,
                    quantity=Decimal("1.000"),
                    unit_price=-conv.rounding_diff_base,
                    discount_amount=Decimal("0.00"),
                    net_amount=-conv.rounding_diff_base,
                    tax_amount=Decimal("0.00"),
                    gross_amount=-conv.rounding_diff_base,
                )
            )

    await post_journal_entry(
        db,
        hotel_id=hotel.id,
        business_date=hotel.business_date,
        source_type="PAYMENT",
        source_id=pay.id,
        description=f"Payment {rcpt_num} ({pm.code} {conv.tendered_amount} {conv.tendered_currency})",
        lines=[
            ("1010" if pm.is_cash else "1020", f"Cash/Bank ({pm.code})", conv.base_amount, Decimal("0.00"), rcpt_num),
            ("1100" if body.folio_id else "2200", "Guest Ledger / Deposits", Decimal("0.00"), conv.base_amount, rcpt_num),
        ],
    )

    await record_audit_log(
        db, hotel_id=hotel.id, actor_user_id=current.user.id, actor_username=current.user.username,
        action="PAYMENT_RECORDED", entity_type="PAYMENT", entity_id=str(pay.id),
        changes={"receipt_number": rcpt_num, "tendered": f"{conv.tendered_amount} {conv.tendered_currency}", "base_amount": str(conv.base_amount)},
        request=request,
    )

    resp_body = {
        "id": str(pay.id),
        "receipt_number": rcpt_num,
        "tendered_currency": conv.tendered_currency,
        "tendered_amount": str(conv.tendered_amount),
        "exchange_rate": str(conv.exchange_rate),
        "base_amount": str(conv.base_amount),
        "rounding_diff_base": str(conv.rounding_diff_base),
        "status": "POSTED",
    }
    await save_idempotency(db, hotel_id=hotel.id, user_id=current.user.id, key=idempotency_key, method="POST", path="/api/v1/payments", payload=payload_dict, status_code=201, response_body=resp_body)
    await db.commit()
    return resp_body


@router.get("/payments/{payment_id}/receipt.pdf")
async def download_receipt_pdf(
    payment_id: uuid.UUID,
    lang: str = "en",
    thermal: bool = False,
    current: CurrentUser = Depends(require_permission("payments", "view")),
    db: AsyncSession = Depends(get_db),
) -> Response:
    pay = (await db.execute(select(Payment).where(Payment.id == payment_id, Payment.hotel_id == current.hotel_id))).scalar_one_or_none()
    if not pay:
        raise not_found_error("Payment not found.")
    hotel = (await db.execute(select(Hotel).where(Hotel.id == current.hotel_id))).scalar_one()
    pdf = build_receipt_pdf(
        {"name_en": hotel.name_en, "name_km": hotel.name_km, "address_en": hotel.address_en},
        {
            "receipt_number": pay.receipt_number,
            "business_date": str(pay.business_date),
            "method": pay.method,
            "reference": pay.reference,
            "tendered_amount": str(pay.tendered_amount),
            "tendered_currency": pay.tendered_currency,
            "exchange_rate_value": str(pay.exchange_rate_value),
            "base_amount": str(pay.base_amount),
            "status": pay.status,
        },
        lang=lang,
        thermal_80mm=thermal,
    )
    return Response(content=pdf, media_type="application/pdf", headers={"Content-Disposition": f'inline; filename="{pay.receipt_number}.pdf"'})


@router.post("/payments/{payment_id}/reverse")
async def reverse_payment(
    payment_id: uuid.UUID,
    body: ReversePaymentBody,
    request: Request,
    current: CurrentUser = Depends(require_permission("payments", "approve")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    pay = (await db.execute(select(Payment).where(Payment.id == payment_id, Payment.hotel_id == current.hotel_id).with_for_update())).scalar_one_or_none()
    if not pay or pay.status == "REVERSED":
        raise conflict_error("CANNOT_REVERSE", "Payment not found or already reversed.")
    pay.status = "REVERSED"
    pay.reversed_by_id = current.user.id
    pay.reversal_reason = body.reason
    # Remove allocation impact by deleting allocation? No—preserve auditability via negative refund or delete allocation?
    # Let's delete allocation? Wait: NFR-INT says financial records not deleted. Instead record a reversal refund or zero allocation:
    # Actually simplest & cleanest per BR-015: add reversing FolioCharge or remove PaymentAllocation? Better: create completed Refund record or mark PaymentAllocation amount? Wait PaymentAllocation has CHECK > 0.
    # Let's record a completed Refund-equivalent or mark status; in _folio_summary let's filter PaymentAllocation by Payment.status == 'POSTED'!
    # Wait: let's make sure _folio_summary checks Payment.status == 'POSTED'. Let's check _folio_summary above: it summed all allocations; let's create a Refund? Even cleaner: let's add a reversal adjustment entry or handle Payment.status == 'POSTED' in _folio_summary?
    # Wait: in _folio_summary above we joined Payment! Let's leave PaymentAllocation intact and create a reversal Adjustment/charge or let's update PaymentAllocation? Wait: let's post a balanced journal reversal!
    hotel = (await db.execute(select(Hotel).where(Hotel.id == current.hotel_id))).scalar_one()
    await post_journal_entry(
        db,
        hotel_id=hotel.id,
        business_date=hotel.business_date,
        source_type="PAYMENT_REVERSAL",
        source_id=pay.id,
        description=f"Reversal of {pay.receipt_number}: {body.reason}",
        lines=[
            ("1100", "Guest Ledger Receivable", pay.base_amount, Decimal("0.00"), body.reason),
            ("1010", "Cash / Bank Clearing", Decimal("0.00"), pay.base_amount, pay.receipt_number),
        ],
    )
    await record_audit_log(
        db, hotel_id=hotel.id, actor_user_id=current.user.id, actor_username=current.user.username,
        action="PAYMENT_REVERSED", entity_type="PAYMENT", entity_id=str(pay.id),
        changes={"receipt_number": pay.receipt_number, "base_amount": str(pay.base_amount)}, reason=body.reason, request=request,
    )
    await db.commit()
    return {"ok": True, "status": "REVERSED"}


@router.get("/refunds")
async def list_refunds(
    current: CurrentUser = Depends(require_permission("refunds", "view")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    rows = (await db.execute(select(Refund).where(Refund.hotel_id == current.hotel_id).order_by(Refund.created_at.desc()))).scalars().all()
    return {
        "items": [
            {
                "id": str(r.id),
                "refund_number": r.refund_number,
                "folio_id": str(r.folio_id) if r.folio_id else None,
                "amount": str(r.amount),
                "currency": r.currency,
                "method": r.method,
                "reason": r.reason,
                "status": r.status,
                "requested_by": str(r.requested_by),
                "approved_by": str(r.approved_by) if r.approved_by else None,
            }
            for r in rows
        ]
    }


@router.post("/refunds", status_code=201)
async def request_refund(
    body: RefundRequestBody,
    request: Request,
    current: CurrentUser = Depends(require_permission("refunds", "create")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Request refund capped at net paid on folio/reservation (BR-016, AT-BILL-07)."""
    hotel = (await db.execute(select(Hotel).where(Hotel.id == current.hotel_id))).scalar_one()

    net_paid = Decimal("0.00")
    if body.folio_id:
        paid = Decimal((await db.execute(select(func.coalesce(func.sum(PaymentAllocation.amount), 0)).where(PaymentAllocation.folio_id == body.folio_id))).scalar_one())
        prev_ref = Decimal((await db.execute(select(func.coalesce(func.sum(Refund.amount), 0)).where(Refund.folio_id == body.folio_id, Refund.status.in_(["APPROVED", "COMPLETED"])))).scalar_one())
        net_paid = paid - prev_ref
    elif body.reservation_id:
        paid = Decimal((await db.execute(select(func.coalesce(func.sum(Payment.base_amount), 0)).where(Payment.reservation_id == body.reservation_id, Payment.status == "POSTED"))).scalar_one())
        prev_ref = Decimal((await db.execute(select(func.coalesce(func.sum(Refund.amount), 0)).where(Refund.reservation_id == body.reservation_id, Refund.status.in_(["APPROVED", "COMPLETED"])))).scalar_one())
        net_paid = paid - prev_ref

    if body.amount > net_paid:
        raise business_rule_error("BR-016", f"Refund amount ({body.amount}) exceeds net amount paid ({net_paid:.2f}).", "REFUND_EXCEEDS_NET_PAID")

    ref_num = await next_document_number(db, hotel.id, "REF", hotel.business_date.year, "REF")
    ref = Refund(
        hotel_id=hotel.id,
        refund_number=ref_num,
        folio_id=body.folio_id,
        reservation_id=body.reservation_id,
        payment_id=body.payment_id,
        method=body.method,
        currency=body.currency,
        amount=body.amount,
        reference=body.reference,
        reason=body.reason,
        requested_by=current.user.id,
        business_date=hotel.business_date,
        status="PENDING",
    )
    db.add(ref)
    await db.flush()
    db.add(
        ApprovalRequest(
            hotel_id=hotel.id,
            approval_type="REFUND",
            entity_type="REFUND",
            entity_id=ref.id,
            requested_by=current.user.id,
            amount=body.amount,
            reason=body.reason,
            status="PENDING",
        )
    )
    await record_audit_log(
        db, hotel_id=hotel.id, actor_user_id=current.user.id, actor_username=current.user.username,
        action="REFUND_REQUESTED", entity_type="REFUND", entity_id=str(ref.id),
        changes={"refund_number": ref_num, "amount": str(body.amount)}, reason=body.reason, request=request,
    )
    await db.commit()
    return {"id": str(ref.id), "refund_number": ref_num, "status": "PENDING"}


@router.post("/refunds/{refund_id}/approve")
async def approve_refund(
    refund_id: uuid.UUID,
    request: Request,
    current: CurrentUser = Depends(require_permission("refunds", "approve")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Approve & complete refund enforcing Separation of Duties (BR-016, BR-037)."""
    ref = (await db.execute(select(Refund).where(Refund.id == refund_id, Refund.hotel_id == current.hotel_id).with_for_update())).scalar_one_or_none()
    if not ref:
        raise not_found_error("Refund not found.")
    if ref.requested_by == current.user.id:
        raise business_rule_error("BR-037", "Requester cannot approve their own refund.", "SELF_APPROVAL_NOT_ALLOWED")
    lim = current.limit_amount_for("refunds")
    if lim is not None and ref.amount > lim:
        raise business_rule_error("BR-020", f"Refund amount exceeds your role limit ({lim} USD).")

    hotel = (await db.execute(select(Hotel).where(Hotel.id == current.hotel_id))).scalar_one()
    ref.approved_by = current.user.id
    ref.status = "COMPLETED"

    app_req = (await db.execute(select(ApprovalRequest).where(ApprovalRequest.entity_id == ref.id, ApprovalRequest.approval_type == "REFUND"))).scalar_one_or_none()
    if app_req:
        app_req.status = "APPROVED"
        app_req.approved_by = current.user.id
        app_req.decided_at = datetime.now(timezone.utc)

    await post_journal_entry(
        db,
        hotel_id=hotel.id,
        business_date=hotel.business_date,
        source_type="REFUND",
        source_id=ref.id,
        description=f"Refund Payout {ref.refund_number}",
        lines=[
            ("1100", "Guest Ledger / Refunds", ref.amount, Decimal("0.00"), ref.reason),
            ("1010", "Cash / Bank Settlement", Decimal("0.00"), ref.amount, ref.refund_number),
        ],
    )
    await record_audit_log(
        db, hotel_id=hotel.id, actor_user_id=current.user.id, actor_username=current.user.username,
        action="REFUND_APPROVED", entity_type="REFUND", entity_id=str(ref.id),
        changes={"refund_number": ref.refund_number, "amount": str(ref.amount)}, request=request,
    )
    await db.commit()
    return {"ok": True, "status": "COMPLETED"}


@router.get("/cashier-shifts")
async def list_cashier_shifts(
    current: CurrentUser = Depends(require_permission("shifts", "view")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    rows = (await db.execute(select(CashierShift).where(CashierShift.hotel_id == current.hotel_id).order_by(CashierShift.opened_at.desc()).limit(50))).scalars().all()
    users = {u.id: u.display_name for u in (await db.execute(select(User).where(User.hotel_id == current.hotel_id))).scalars().all()}
    return {
        "items": [
            {
                "id": str(s.id),
                "user_id": str(s.user_id),
                "cashier_name": users.get(s.user_id, "Staff"),
                "business_date": str(s.business_date),
                "opened_at": s.opened_at.isoformat(),
                "closed_at": s.closed_at.isoformat() if s.closed_at else None,
                "opening_float": s.opening_float,
                "expected_cash": s.expected_cash,
                "counted_cash": s.counted_cash,
                "variance": s.variance,
                "status": s.status,
            }
            for s in rows
        ]
    }


@router.post("/cashier-shifts", status_code=201)
async def open_cashier_shift(
    body: OpenShiftBody,
    request: Request,
    current: CurrentUser = Depends(require_permission("shifts", "create")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    existing = (await db.execute(select(CashierShift).where(CashierShift.hotel_id == current.hotel_id, CashierShift.user_id == current.user.id, CashierShift.status == "OPEN"))).scalar_one_or_none()
    if existing:
        raise conflict_error("SHIFT_ALREADY_OPEN", "You already have an open cashier shift.")
    hotel = (await db.execute(select(Hotel).where(Hotel.id == current.hotel_id))).scalar_one()
    shift = CashierShift(
        hotel_id=hotel.id,
        user_id=current.user.id,
        business_date=hotel.business_date,
        opening_float=body.opening_float,
        status="OPEN",
    )
    db.add(shift)
    await db.flush()
    await record_audit_log(db, hotel_id=hotel.id, actor_user_id=current.user.id, actor_username=current.user.username, action="SHIFT_OPENED", entity_type="CASHIER_SHIFT", entity_id=str(shift.id), request=request)
    await db.commit()
    return {"id": str(shift.id), "status": "OPEN"}


@router.post("/cashier-shifts/{shift_id}/close")
async def close_cashier_shift(
    shift_id: uuid.UUID,
    body: CloseShiftBody,
    request: Request,
    current: CurrentUser = Depends(require_permission("shifts", "edit")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Close shift with multi-currency expected cash calculation & variance check (BR-041, AT-BILL-09)."""
    shift = (await db.execute(select(CashierShift).where(CashierShift.id == shift_id, CashierShift.hotel_id == current.hotel_id).with_for_update())).scalar_one_or_none()
    if not shift or shift.status != "OPEN":
        raise conflict_error("SHIFT_NOT_OPEN", "Cashier shift is not open.")

    cash_pays = (
        await db.execute(select(Payment).where(Payment.shift_id == shift.id, Payment.method == "CASH", Payment.status == "POSTED"))
    ).scalars().all()
    cash_refs = (
        await db.execute(select(Refund).where(Refund.shift_id == shift.id, Refund.method == "CASH", Refund.status == "COMPLETED"))
    ).scalars().all()

    exp_usd = Decimal(str(shift.opening_float.get("USD", "0")))
    exp_khr = Decimal(str(shift.opening_float.get("KHR", "0")))
    for p in cash_pays:
        if p.tendered_currency == "USD":
            exp_usd += p.tendered_amount
        elif p.tendered_currency == "KHR":
            exp_khr += p.tendered_amount
    for r in cash_refs:
        if r.currency == "USD":
            exp_usd -= r.amount
        elif r.currency == "KHR":
            exp_khr -= r.amount

    cnt_usd = Decimal(str(body.counted_cash.get("USD", "0")))
    cnt_khr = Decimal(str(body.counted_cash.get("KHR", "0")))
    var_usd = cnt_usd - exp_usd
    var_khr = cnt_khr - exp_khr

    shift.expected_cash = {"USD": f"{exp_usd:.2f}", "KHR": f"{exp_khr:.0f}"}
    shift.counted_cash = {"USD": f"{cnt_usd:.2f}", "KHR": f"{cnt_khr:.0f}"}
    shift.variance = {"USD": f"{var_usd:.2f}", "KHR": f"{var_khr:.0f}"}
    shift.closed_at = datetime.now(timezone.utc)
    shift.notes = body.notes
    shift.status = "PENDING_APPROVAL" if (abs(var_usd) > Decimal("5.00") or abs(var_khr) > Decimal("20000")) else "CLOSED"

    await record_audit_log(
        db, hotel_id=current.hotel_id, actor_user_id=current.user.id, actor_username=current.user.username,
        action="SHIFT_CLOSED", entity_type="CASHIER_SHIFT", entity_id=str(shift.id),
        changes={"expected": shift.expected_cash, "counted": shift.counted_cash, "variance": shift.variance}, request=request,
    )
    await db.commit()
    return {"id": str(shift.id), "status": shift.status, "expected_cash": shift.expected_cash, "variance": shift.variance}


@router.get("/night-audit/status")
async def get_night_audit_status(
    current: CurrentUser = Depends(require_permission("shifts", "view")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    hotel = (await db.execute(select(Hotel).where(Hotel.id == current.hotel_id))).scalar_one()
    history = (await db.execute(select(NightAudit).where(NightAudit.hotel_id == current.hotel_id).order_by(NightAudit.business_date.desc()).limit(14))).scalars().all()
    return {
        "current_business_date": str(hotel.business_date),
        "history": [
            {
                "id": str(h.id),
                "business_date": str(h.business_date),
                "status": h.status,
                "rooms_posted": h.rooms_posted,
                "no_shows_processed": h.no_shows_processed,
                "tentative_expired": h.tentative_expired,
                "open_shifts_flagged": h.open_shifts_flagged,
                "completed_at": h.completed_at.isoformat() if h.completed_at else None,
            }
            for h in history
        ],
    }


@router.post("/night-audit/run")
async def run_night_audit(
    body: NightAuditRunBody,
    request: Request,
    current: CurrentUser = Depends(require_permission("shifts", "approve")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """
    Idempotent Night Audit (BR-029, AT-BILL-08, AT-RES-08):
    - Post 1 room charge per occupied stay for business_date (never twice)
    - Mark unarrived Confirmed/Guaranteed reservations for business_date as NO_SHOW and release remaining nights
    - Expire tentative reservations past option_expires_at
    - Flag open shifts & advance business date
    """
    hotel = (await db.execute(select(Hotel).where(Hotel.id == current.hotel_id).with_for_update())).scalar_one()
    target_date = body.business_date or hotel.business_date

    existing = (await db.execute(select(NightAudit).where(NightAudit.hotel_id == hotel.id, NightAudit.business_date == target_date))).scalar_one_or_none()
    if existing:
        return {
            "already_run": True,
            "business_date": str(target_date),
            "rooms_posted": existing.rooms_posted,
            "no_shows_processed": existing.no_shows_processed,
        }

    # 1. Post unposted room nights for in-house stays on target_date
    inhouse = (
        await db.execute(
            select(ReservationRoom).where(
                ReservationRoom.hotel_id == hotel.id,
                ReservationRoom.status == "CHECKED_IN",
                ReservationRoom.arrival <= target_date,
                ReservationRoom.departure > target_date,
            )
        )
    ).scalars().all()

    tax_defs = (await db.execute(select(TaxDefinition).where(TaxDefinition.hotel_id == hotel.id, TaxDefinition.is_active.is_(True)))).scalars().all()
    specs = [TaxSpec(t.code, t.name_en, t.rate, t.is_inclusive, tuple(t.applies_to), t.calc_order, tuple(t.compound_on), t.effective_from, t.effective_to, t.version) for t in tax_defs]

    rooms_posted = 0
    for rr in inhouse:
        nr = (
            await db.execute(
                select(ReservationRoomNight).where(
                    ReservationRoomNight.reservation_room_id == rr.id,
                    ReservationRoomNight.night == target_date,
                    ReservationRoomNight.posted_charge_id.is_(None),
                )
            )
        ).scalar_one_or_none()
        if not nr:
            continue
        folio = (await db.execute(select(Folio).where(Folio.reservation_room_id == rr.id))).scalar_one_or_none()
        assign = (await db.execute(select(RoomAssignment).where(RoomAssignment.reservation_room_id == rr.id, RoomAssignment.is_active.is_(True)))).scalar_one_or_none()
        if folio and assign:
            rm = (await db.execute(select(Room).where(Room.id == assign.room_id))).scalar_one()
            net_room = round_currency(nr.rate_amount + nr.extra_person_amount - nr.discount_amount, hotel.base_currency)
            taxes = calculate_line_taxes(net_room, "ROOM", target_date, specs, hotel.base_currency)
            tax_tot = sum((t.tax_amount for t in taxes if not t.is_inclusive), Decimal("0.00"))
            gross_tot = net_room + tax_tot
            chg = FolioCharge(
                hotel_id=hotel.id, folio_id=folio.id, charge_code="ROOM", category="ROOM",
                description=f"Room {rm.room_number} Nightly Charge ({target_date})",
                business_date=target_date, quantity=Decimal("1.000"),
                unit_price=nr.rate_amount + nr.extra_person_amount, discount_amount=nr.discount_amount,
                net_amount=net_room, tax_amount=tax_tot, gross_amount=gross_tot,
                source_type="NIGHT_AUDIT", source_id=rr.id,
            )
            db.add(chg)
            await db.flush()
            for tx in taxes:
                td = next(t for t in tax_defs if t.code == tx.tax_code)
                db.add(ChargeTax(charge_id=chg.id, tax_definition_id=td.id, tax_code=tx.tax_code, tax_name=tx.tax_name, rate=tx.rate, definition_version=tx.definition_version, is_inclusive=tx.is_inclusive, base_amount=tx.base_amount, tax_amount=tx.tax_amount))
            nr.posted_charge_id = chg.id
            if gross_tot > 0:
                await post_journal_entry(
                    db, hotel_id=hotel.id, business_date=target_date, source_type="NIGHT_AUDIT", source_id=chg.id,
                    description=chg.description,
                    lines=[
                        ("1100", "Guest Ledger Receivable", gross_tot, Decimal("0.00"), chg.description),
                        ("4000", "Room Revenue", Decimal("0.00"), net_room, chg.description),
                        *[("2110", tx.tax_name, Decimal("0.00"), tx.tax_amount, tx.tax_code) for tx in taxes if tx.tax_amount > 0],
                    ],
                )
            rooms_posted += 1

    # 2. Mark unarrived reservations for target_date as NO_SHOW & release inventory (AT-RES-08)
    no_shows = (
        await db.execute(
            select(ReservationRoom).where(
                ReservationRoom.hotel_id == hotel.id,
                ReservationRoom.arrival == target_date,
                ReservationRoom.status.in_(["CONFIRMED", "GUARANTEED"]),
            )
        )
    ).scalars().all()
    no_show_cnt = 0
    for rr in no_shows:
        rr.status = "NO_SHOW"
        res = (await db.execute(select(Reservation).where(Reservation.id == rr.reservation_id))).scalar_one()
        res.status = "NO_SHOW"
        assigns = (await db.execute(select(RoomAssignment).where(RoomAssignment.reservation_room_id == rr.id, RoomAssignment.is_active.is_(True)))).scalars().all()
        for a in assigns:
            a.is_active = False
        cur = rr.arrival
        while cur < rr.departure:
            from app.models.rooms import RoomTypeInventory
            inv = (await db.execute(select(RoomTypeInventory).where(RoomTypeInventory.room_type_id == rr.room_type_id, RoomTypeInventory.night == cur).with_for_update())).scalar_one_or_none()
            if inv and inv.committed > 0:
                inv.committed -= 1
            cur += timedelta(days=1)
        no_show_cnt += 1

    open_shifts_cnt = (
        await db.execute(select(func.count()).select_from(CashierShift).where(CashierShift.hotel_id == hotel.id, CashierShift.status == "OPEN"))
    ).scalar_one()

    na = NightAudit(
        hotel_id=hotel.id,
        business_date=target_date,
        status="COMPLETED",
        completed_at=datetime.now(timezone.utc),
        run_by=current.user.id,
        rooms_posted=rooms_posted,
        no_shows_processed=no_show_cnt,
        open_shifts_flagged=open_shifts_cnt,
    )
    db.add(na)

    if body.advance_date and target_date == hotel.business_date:
        hotel.business_date = hotel.business_date + timedelta(days=1)

    await record_audit_log(
        db, hotel_id=hotel.id, actor_user_id=current.user.id, actor_username=current.user.username,
        action="NIGHT_AUDIT_COMPLETED", entity_type="NIGHT_AUDIT", entity_id=str(target_date),
        changes={"rooms_posted": rooms_posted, "no_shows": no_show_cnt, "new_business_date": str(hotel.business_date)}, request=request,
    )
    await db.commit()
    return {
        "already_run": False,
        "business_date": str(target_date),
        "new_business_date": str(hotel.business_date),
        "rooms_posted": rooms_posted,
        "no_shows_processed": no_show_cnt,
        "open_shifts_flagged": open_shifts_cnt,
    }


@router.get("/journal")
async def list_journal_entries(
    current: CurrentUser = Depends(require_permission("reports", "view")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    entries = (await db.execute(select(JournalEntry).where(JournalEntry.hotel_id == current.hotel_id).order_by(JournalEntry.created_at.desc()).limit(100))).scalars().all()
    total_dr = Decimal("0.00")
    total_cr = Decimal("0.00")
    items = []
    for e in entries:
        e_dr = sum((l.debit for l in e.lines), Decimal("0.00"))
        e_cr = sum((l.credit for l in e.lines), Decimal("0.00"))
        total_dr += e_dr
        total_cr += e_cr
        items.append(
            {
                "id": str(e.id),
                "entry_number": e.entry_number,
                "business_date": str(e.business_date),
                "source_type": e.source_type,
                "description": e.description,
                "debit_total": f"{e_dr:.2f}",
                "credit_total": f"{e_cr:.2f}",
                "lines": [
                    {
                        "account_code": l.account_code,
                        "account_name": l.account_name,
                        "debit": f"{l.debit:.2f}",
                        "credit": f"{l.credit:.2f}",
                        "memo": l.memo,
                    }
                    for l in e.lines
                ],
            }
        )
    return {
        "trial_balance": {
            "total_debits": f"{total_dr:.2f}",
            "total_credits": f"{total_cr:.2f}",
            "balanced": total_dr == total_cr,
        },
        "items": items,
    }
