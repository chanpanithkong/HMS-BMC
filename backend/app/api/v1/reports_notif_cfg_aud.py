from __future__ import annotations

import hashlib
import hmac
import uuid
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, File, Form, Header, Request, Response, UploadFile, status
from psycopg.types.range import Range
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.database import get_db
from app.core.deps import CurrentUser, require_permission
from app.core.exceptions import (
    AppError,
    bad_request_error,
    business_rule_error,
    conflict_error,
    forbidden_error,
    not_found_error,
)
from app.core.security import generate_booking_ref, generate_opaque_token, hash_password, hash_token
from app.models.auth import Hotel, Role, User, UserRole, UserSession
from app.models.base import AuditLog, DocumentTemplate, HotelSetting, StoredFile
from app.models.billing import (
    ExchangeRate,
    NumberingSeries,
    Payment,
    PaymentMethod,
    TaxDefinition,
)
from app.models.guests_res import Guest, Reservation, ReservationRoom, ReservationRoomNight
from app.models.operations import (
    Notification,
    NotificationDelivery,
    NotificationTemplate,
)
from app.models.rooms import RatePlan, RoomRate, RoomType, RoomTypeInventory
from app.services.common import next_document_number, record_audit_log
from app.services.engines import RateRule, calculate_stay_pricing
from app.services.pdf_service import build_report_pdf
from app.services.report_service import REPORT_CATALOG, export_report_excel, get_report_meta, run_report
from app.services.storage_service import storage_service, validate_upload

router = APIRouter(tags=["reports_notif_cfg_aud_portal"])
settings = get_settings()

_PORTAL_RATE_HITS: dict[str, list[datetime]] = {}


def _check_portal_rate_limit(ip: str) -> None:
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(minutes=1)
    hits = [t for t in _PORTAL_RATE_HITS.get(ip, []) if t > cutoff]
    if len(hits) >= settings.RATE_LIMIT_PORTAL_PER_MIN:
        raise AppError(status.HTTP_429_TOO_MANY_REQUESTS, "RATE_LIMIT_EXCEEDED", "Rate limit exceeded.")
    hits.append(now)
    _PORTAL_RATE_HITS[ip] = hits


# --- REPORTS (Module 14) ---
class RunReportBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    date_from: date
    date_to: date
    room_type_id: uuid.UUID | None = None
    format: str = Field(default="json", pattern="^(json|pdf|xlsx)$")


@router.get("/reports")
async def list_reports(
    current: CurrentUser = Depends(require_permission("reports", "view")),
) -> dict[str, Any]:
    allowed = [
        r for r in REPORT_CATALOG
        if any(rc in current.role_codes for rc in r["roles"]) or "OWNER" in current.role_codes or "GM" in current.role_codes
    ]
    return {"items": allowed}


@router.post("/reports/{report_id}/run")
async def execute_report(
    report_id: str,
    body: RunReportBody,
    request: Request,
    current: CurrentUser = Depends(require_permission("reports", "view")),
    db: AsyncSession = Depends(get_db),
) -> Any:
    meta = get_report_meta(report_id)
    if not meta:
        raise not_found_error("Report not found.")
    if not any(rc in current.role_codes for rc in meta["roles"]):
        raise forbidden_error(f"Role not authorised to access {report_id}.")
    if body.format in ("pdf", "xlsx") and not current.can("reports", "export"):
        raise forbidden_error("Missing reports.export permission.")
    if body.date_to < body.date_from:
        raise bad_request_error("INVALID_DATE_RANGE", "date_to must be >= date_from.")

    data = await run_report(db, current.hotel_id, report_id, body.date_from, body.date_to, body.room_type_id)

    if body.format in ("pdf", "xlsx"):
        await record_audit_log(
            db, hotel_id=current.hotel_id, actor_user_id=current.user.id, actor_username=current.user.username,
            action="REPORT_EXPORTED", entity_type="REPORT", entity_id=report_id,
            changes={"format": body.format, "filters": data["filters"], "row_count": len(data["rows"])},
            request=request,
        )
        await db.commit()

    if body.format == "xlsx":
        xlsx_bytes = export_report_excel(data, current.user.display_name)
        return Response(
            content=xlsx_bytes,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f'attachment; filename="{report_id}_{body.date_from}.xlsx"'},
        )
    if body.format == "pdf":
        pdf_bytes = build_report_pdf(data["hotel"], meta, data["columns"], data["rows"], data["summary"], current.user.display_name)
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": f'inline; filename="{report_id}_{body.date_from}.pdf"'},
        )
    return data


# --- NOTIFICATIONS (Module 15) ---
@router.get("/notifications")
async def list_notifications(
    current: CurrentUser = Depends(require_permission("dashboard", "view")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    rows = (
        await db.execute(
            select(Notification)
            .where(
                Notification.hotel_id == current.hotel_id,
                (Notification.recipient_user_id == current.user.id)
                | (Notification.recipient_role_code.in_(list(current.role_codes)))
                | (Notification.recipient_user_id.is_(None) & Notification.recipient_role_code.is_(None)),
            )
            .order_by(Notification.created_at.desc())
            .limit(40)
        )
    ).scalars().all()
    templates = (await db.execute(select(NotificationTemplate).where(NotificationTemplate.hotel_id == current.hotel_id))).scalars().all()
    deliveries = (await db.execute(select(NotificationDelivery).where(NotificationDelivery.hotel_id == current.hotel_id).order_by(NotificationDelivery.created_at.desc()).limit(20))).scalars().all()
    return {
        "unread_count": sum(1 for n in rows if not n.is_read),
        "items": [
            {
                "id": str(n.id),
                "category": n.category,
                "severity": n.severity,
                "title_en": n.title_en,
                "title_km": n.title_km,
                "message_en": n.message_en,
                "message_km": n.message_km,
                "link_path": n.link_path,
                "is_read": n.is_read,
                "created_at": n.created_at.isoformat(),
            }
            for n in rows
        ],
        "templates": [{"id": str(t.id), "event_code": t.event_code, "channel": t.channel, "language": t.language, "subject": t.subject} for t in templates],
        "deliveries": [{"id": str(d.id), "event_code": d.event_code, "channel": d.channel, "recipient": d.recipient_address, "status": d.status, "attempts": d.attempts} for d in deliveries],
    }


@router.post("/notifications/{notif_id}/read")
async def mark_notification_read(
    notif_id: uuid.UUID,
    current: CurrentUser = Depends(require_permission("dashboard", "view")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    n = (await db.execute(select(Notification).where(Notification.id == notif_id, Notification.hotel_id == current.hotel_id))).scalar_one_or_none()
    if n:
        n.is_read = True
        await db.commit()
    return {"ok": True}


@router.post("/notifications/read-all")
async def mark_all_notifications_read(
    current: CurrentUser = Depends(require_permission("dashboard", "view")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    rows = (await db.execute(select(Notification).where(Notification.hotel_id == current.hotel_id, Notification.is_read.is_(False)))).scalars().all()
    for n in rows:
        n.is_read = True
    await db.commit()
    return {"ok": True}


# --- SETTINGS & CONFIGURATION (Module 17) ---
class HotelProfileUpdateBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name_en: str | None = None
    name_km: str | None = None
    legal_name_en: str | None = None
    tax_id: str | None = None
    address_en: str | None = None
    address_km: str | None = None
    phone: str | None = None
    email: str | None = None
    check_in_time: str | None = None
    check_out_time: str | None = None
    default_language: str | None = Field(default=None, pattern="^(en|km)$")
    primary_color: str | None = None


class ExchangeRateCreateBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    from_currency: str = Field(default="USD", min_length=3, max_length=3)
    to_currency: str = Field(default="KHR", min_length=3, max_length=3)
    rate: Decimal = Field(gt=0)
    source: str = "NBC Reference"


class TaxDefinitionCreateBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: str = Field(min_length=2, max_length=30)
    name_en: str = Field(min_length=2, max_length=120)
    name_km: str | None = None
    rate: Decimal = Field(ge=0, le=1)
    is_inclusive: bool = False
    applies_to: list[str] = Field(default_factory=lambda: ["ROOM", "F&B"])
    calc_order: int = 1
    compound_on: list[str] = Field(default_factory=list)
    effective_from: date


@router.get("/settings/overview")
async def get_settings_overview(
    current: CurrentUser = Depends(require_permission("settings", "view")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    hotel = (await db.execute(select(Hotel).where(Hotel.id == current.hotel_id))).scalar_one()
    rates = (await db.execute(select(ExchangeRate).where(ExchangeRate.hotel_id == hotel.id).order_by(ExchangeRate.effective_from.desc()).limit(20))).scalars().all()
    taxes = (await db.execute(select(TaxDefinition).where(TaxDefinition.hotel_id == hotel.id).order_by(TaxDefinition.calc_order, TaxDefinition.effective_from.desc()))).scalars().all()
    methods = (await db.execute(select(PaymentMethod).where(PaymentMethod.hotel_id == hotel.id))).scalars().all()
    series = (await db.execute(select(NumberingSeries).where(NumberingSeries.hotel_id == hotel.id).order_by(NumberingSeries.doc_type))).scalars().all()
    templates = (await db.execute(select(DocumentTemplate).where(DocumentTemplate.hotel_id == hotel.id))).scalars().all()
    h_settings = (await db.execute(select(HotelSetting).where(HotelSetting.hotel_id == hotel.id, HotelSetting.is_active.is_(True)))).scalars().all()

    return {
        "hotel": {
            "id": str(hotel.id),
            "code": hotel.code,
            "name_en": hotel.name_en,
            "name_km": hotel.name_km,
            "legal_name_en": hotel.legal_name_en,
            "tax_id": hotel.tax_id,
            "address_en": hotel.address_en,
            "address_km": hotel.address_km,
            "phone": hotel.phone,
            "email": hotel.email,
            "base_currency": hotel.base_currency,
            "enabled_currencies": hotel.enabled_currencies,
            "timezone": hotel.timezone,
            "business_date": str(hotel.business_date),
            "check_in_time": hotel.check_in_time,
            "check_out_time": hotel.check_out_time,
            "default_language": hotel.default_language,
            "primary_color": hotel.primary_color,
        },
        "exchange_rates": [{"id": str(r.id), "from_currency": r.from_currency, "to_currency": r.to_currency, "rate": str(r.rate), "effective_from": r.effective_from.isoformat(), "source": r.source, "is_used": r.is_used} for r in rates],
        "tax_definitions": [{"id": str(t.id), "code": t.code, "name_en": t.name_en, "name_km": t.name_km, "rate": str(t.rate), "is_inclusive": t.is_inclusive, "applies_to": t.applies_to, "calc_order": t.calc_order, "compound_on": t.compound_on, "effective_from": str(t.effective_from), "version": t.version, "is_active": t.is_active} for t in taxes],
        "payment_methods": [{"id": str(m.id), "code": m.code, "name_en": m.name_en, "name_km": m.name_km, "requires_reference": m.requires_reference, "is_cash": m.is_cash, "is_active": m.is_active} for m in methods],
        "numbering_series": [{"doc_type": s.doc_type, "year": s.year, "prefix": s.prefix, "next_number": s.next_number} for s in series],
        "document_templates": [{"id": str(dt.id), "doc_type": dt.doc_type, "language": dt.language, "name": dt.name, "body_html": dt.body_html} for dt in templates],
        "hotel_settings": [{"group": hs.setting_group, "key": hs.setting_key, "value": hs.value_json} for hs in h_settings],
    }


@router.patch("/settings/profile")
async def update_hotel_profile(
    body: HotelProfileUpdateBody,
    request: Request,
    current: CurrentUser = Depends(require_permission("settings", "edit")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    hotel = (await db.execute(select(Hotel).where(Hotel.id == current.hotel_id))).scalar_one()
    before = {"check_in_time": hotel.check_in_time, "check_out_time": hotel.check_out_time, "name_en": hotel.name_en}
    for fld in ("name_en", "name_km", "legal_name_en", "tax_id", "address_en", "address_km", "phone", "email", "check_in_time", "check_out_time", "default_language", "primary_color"):
        val = getattr(body, fld)
        if val is not None:
            setattr(hotel, fld, val)
    await record_audit_log(
        db, hotel_id=hotel.id, actor_user_id=current.user.id, actor_username=current.user.username,
        action="HOTEL_SETTINGS_UPDATED", entity_type="HOTEL", entity_id=str(hotel.id),
        changes={"before": before, "after": {"check_in_time": hotel.check_in_time, "check_out_time": hotel.check_out_time, "name_en": hotel.name_en}},
        request=request,
    )
    await db.commit()
    return {"ok": True}


@router.post("/exchange-rates", status_code=201)
async def create_exchange_rate(
    body: ExchangeRateCreateBody,
    request: Request,
    current: CurrentUser = Depends(require_permission("settings", "edit")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    er = ExchangeRate(
        hotel_id=current.hotel_id, from_currency=body.from_currency.upper(), to_currency=body.to_currency.upper(),
        rate=body.rate, source=body.source, effective_from=datetime.now(timezone.utc), created_by=current.user.id,
    )
    db.add(er)
    await record_audit_log(db, hotel_id=current.hotel_id, actor_user_id=current.user.id, actor_username=current.user.username, action="EXCHANGE_RATE_ADDED", entity_type="EXCHANGE_RATE", entity_id=str(er.id), changes={"pair": f"{er.from_currency}->{er.to_currency}", "rate": str(er.rate)}, request=request)
    await db.commit()
    return {"id": str(er.id), "rate": str(er.rate)}


@router.patch("/exchange-rates/{rate_id}")
async def reject_exchange_rate_edit(
    rate_id: uuid.UUID,
    current: CurrentUser = Depends(require_permission("settings", "edit")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Never edit an exchange rate once used (BR-044, AT-CFG-02)."""
    er = (await db.execute(select(ExchangeRate).where(ExchangeRate.id == rate_id, ExchangeRate.hotel_id == current.hotel_id))).scalar_one_or_none()
    if not er:
        raise not_found_error("Exchange rate not found.")
    if er.is_used:
        raise business_rule_error("BR-044", "Exchange rate has already been used and cannot be edited. Enter a new effective rate instead.", "EXCHANGE_RATE_IMMUTABLE")
    raise business_rule_error("BR-044", "Exchange rates are append-only; create a new effective rate.", "EXCHANGE_RATE_IMMUTABLE")


@router.post("/tax-definitions", status_code=201)
async def create_tax_definition(
    body: TaxDefinitionCreateBody,
    request: Request,
    current: CurrentUser = Depends(require_permission("settings", "edit")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    td = TaxDefinition(
        hotel_id=current.hotel_id, code=body.code.upper(), name_en=body.name_en, name_km=body.name_km,
        rate=body.rate, is_inclusive=body.is_inclusive, applies_to=body.applies_to,
        calc_order=body.calc_order, compound_on=body.compound_on, effective_from=body.effective_from,
    )
    db.add(td)
    await record_audit_log(db, hotel_id=current.hotel_id, actor_user_id=current.user.id, actor_username=current.user.username, action="TAX_DEFINITION_CREATED", entity_type="TAX_DEFINITION", entity_id=str(td.id), changes={"code": td.code, "rate": str(td.rate)}, request=request)
    await db.commit()
    return {"id": str(td.id), "code": td.code}


# --- AUDIT TRAIL (Module 18) ---
@router.get("/audit-logs")
async def list_audit_logs(
    entity_type: str | None = None,
    action: str | None = None,
    actor: str | None = None,
    limit: int = 100,
    current: CurrentUser = Depends(require_permission("audit", "view")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    q = select(AuditLog).where((AuditLog.hotel_id == current.hotel_id) | (AuditLog.hotel_id.is_(None)))
    if entity_type:
        q = q.where(AuditLog.entity_type == entity_type)
    if action:
        q = q.where(AuditLog.action.ilike(f"%{action}%"))
    if actor:
        q = q.where(AuditLog.actor_username.ilike(f"%{actor}%"))
    rows = (await db.execute(q.order_by(AuditLog.occurred_at.desc()).limit(min(limit, 100)))).scalars().all()
    return {
        "items": [
            {
                "id": r.id,
                "occurred_at": r.occurred_at.isoformat(),
                "actor_username": r.actor_username,
                "action": r.action,
                "entity_type": r.entity_type,
                "entity_id": r.entity_id,
                "changes": r.changes_json,
                "reason": r.reason,
                "request_id": r.request_id,
                "ip_address": r.ip_address,
            }
            for r in rows
        ]
    }


# --- ATTACHMENTS (SEC-004, SEC-005) ---
@router.post("/attachments", status_code=201)
async def upload_attachment(
    category: str = Form(default="general"),
    entity_type: str | None = Form(default=None),
    entity_id: str | None = Form(default=None),
    file: UploadFile = File(...),
    current: CurrentUser = Depends(require_permission("dashboard", "view")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    data = await file.read()
    ext, mime = validate_upload(file.filename or "upload.bin", data)
    obj_key = storage_service.build_object_key(current.hotel_id, category, ext)
    storage_service.put_object(obj_key, data, mime)
    sf = StoredFile(
        hotel_id=current.hotel_id, bucket=settings.S3_BUCKET, object_key=obj_key,
        original_filename=file.filename or f"file{ext}", content_type=mime,
        size_bytes=len(data), sha256=storage_service.sha256_hex(data),
        category=category, entity_type=entity_type, entity_id=entity_id, created_by=current.user.id,
    )
    db.add(sf)
    await db.commit()
    return {"id": str(sf.id), "filename": sf.original_filename, "content_type": mime, "size_bytes": len(data)}


@router.get("/attachments/{file_id}/presigned")
async def get_attachment_presigned(
    file_id: uuid.UUID,
    current: CurrentUser = Depends(require_permission("dashboard", "view")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    sf = (await db.execute(select(StoredFile).where(StoredFile.id == file_id, StoredFile.hotel_id == current.hotel_id))).scalar_one_or_none()
    if not sf:
        raise not_found_error("Attachment not found.")
    url = storage_service.generate_presigned_url(sf.object_key, expires_seconds=900)
    return {"id": str(sf.id), "url": url, "expires_seconds": 900}


@router.get("/attachments/{file_id}/download")
async def download_attachment(
    file_id: uuid.UUID,
    current: CurrentUser = Depends(require_permission("dashboard", "view")),
    db: AsyncSession = Depends(get_db),
) -> Response:
    sf = (await db.execute(select(StoredFile).where(StoredFile.id == file_id, StoredFile.hotel_id == current.hotel_id))).scalar_one_or_none()
    if not sf:
        raise not_found_error("Attachment not found.")
    data = storage_service.get_object_bytes(sf.object_key)
    return Response(content=data, media_type=sf.content_type, headers={"Content-Disposition": f'inline; filename="{sf.original_filename}"'})


# --- GUEST PORTAL (Module 16) ---
class PortalRegisterBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    phone_e164: str | None = None
    password: str = Field(min_length=12, max_length=200)


class PortalBookBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    room_type_id: uuid.UUID
    rate_plan_id: uuid.UUID
    arrival: date
    departure: date
    adults: int = Field(default=2, ge=1)
    children: int = Field(default=0, ge=0)
    first_name: str = Field(min_length=1)
    last_name: str = Field(min_length=1)
    email: EmailStr
    phone_e164: str | None = None
    require_prepayment: bool = True


class PortalGatewayWebhookBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    event_id: str
    booking_ref: str
    status: str = Field(pattern="^(PAID|FAILED)$")
    amount: Decimal
    gateway_reference: str
    signature: str


@router.get("/portal/availability")
async def portal_public_availability(
    request: Request,
    arrival: date,
    departure: date,
    adults: int = 2,
    children: int = 0,
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Public availability search without exposing other guests' data (FR-PORTAL-003)."""
    ip = request.client.host if request.client else "unknown"
    _check_portal_rate_limit(ip)
    if departure <= arrival:
        raise business_rule_error("BR-002", "Departure must be after arrival.")

    hotel = (await db.execute(select(Hotel).where(Hotel.is_active.is_(True)).limit(1))).scalar_one()
    rts = (await db.execute(select(RoomType).where(RoomType.hotel_id == hotel.id, RoomType.is_active.is_(True)))).scalars().all()
    plans = (await db.execute(select(RatePlan).where(RatePlan.hotel_id == hotel.id, RatePlan.is_active.is_(True), RatePlan.is_public.is_(True)))).scalars().all()

    out = []
    for rt in rts:
        if adults > rt.max_adults or (adults + children) > rt.max_occupancy:
            continue
        cur = arrival
        min_avail = 999
        while cur < departure:
            inv = (await db.execute(select(RoomTypeInventory).where(RoomTypeInventory.room_type_id == rt.id, RoomTypeInventory.night == cur))).scalar_one_or_none()
            avail = (inv.sellable - inv.committed) if inv else 0
            min_avail = min(min_avail, max(0, avail))
            cur += timedelta(days=1)
        if min_avail <= 0:
            continue
        plan_quotes = []
        for pl in plans:
            rate_rows = (await db.execute(select(RoomRate).where(RoomRate.rate_plan_id == pl.id, RoomRate.room_type_id == rt.id, RoomRate.is_active.is_(True)))).scalars().all()
            rules = [RateRule(r.rate_kind, r.amount, r.valid_from, r.valid_to, tuple(r.weekdays) if r.weekdays else None) for r in rate_rows]
            priced = calculate_stay_pricing(arrival, departure, rules, adults, children, rt.base_occupancy)
            tot = sum((n.net_amount for n in priced), Decimal("0.00"))
            plan_quotes.append({"rate_plan_id": str(pl.id), "name_en": pl.name_en, "name_km": pl.name_km, "meal_plan": pl.meal_plan, "total": str(tot)})
        out.append({"room_type_id": str(rt.id), "code": rt.code, "name_en": rt.name_en, "name_km": rt.name_km, "description_en": rt.description_en, "description_km": rt.description_km, "available_count": min_avail, "rate_plans": plan_quotes})

    return {"hotel": {"name_en": hotel.name_en, "name_km": hotel.name_km, "check_in_time": hotel.check_in_time, "check_out_time": hotel.check_out_time}, "room_types": out}


@router.post("/portal/register", status_code=201)
async def portal_register(
    body: PortalRegisterBody,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    ip = request.client.host if request.client else "unknown"
    _check_portal_rate_limit(ip)
    hotel = (await db.execute(select(Hotel).where(Hotel.is_active.is_(True)).limit(1))).scalar_one()
    dup = (await db.execute(select(User).where(User.email == body.email))).scalar_one_or_none()
    if dup:
        raise conflict_error("EMAIL_EXISTS", "Email already registered.")
    guest_role = (await db.execute(select(Role).where(Role.hotel_id == hotel.id, Role.code == "GUEST"))).scalar_one()
    u = User(hotel_id=hotel.id, username=body.email, email=body.email, display_name=f"{body.first_name} {body.last_name}", phone=body.phone_e164, password_hash=hash_password(body.password), realm="guest", status="ACTIVE", is_active=True)
    db.add(u)
    await db.flush()
    db.add(UserRole(user_id=u.id, role_id=guest_role.id))
    g = Guest(hotel_id=hotel.id, first_name=body.first_name, last_name=body.last_name, email=body.email, phone_e164=body.phone_e164, portal_user_id=u.id)
    db.add(g)
    await db.commit()
    return {"user_id": str(u.id), "guest_id": str(g.id), "email": u.email}


@router.post("/portal/reservations", status_code=201)
async def portal_create_booking(
    body: PortalBookBody,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Create online reservation with 10-min inventory hold until gateway confirmation (FR-PORTAL-005..008)."""
    ip = request.client.host if request.client else "unknown"
    _check_portal_rate_limit(ip)
    hotel = (await db.execute(select(Hotel).where(Hotel.is_active.is_(True)).limit(1))).scalar_one()
    if body.departure <= body.arrival or body.arrival < hotel.business_date:
        raise business_rule_error("BR-002", "Invalid arrival or departure dates.")

    rt = (await db.execute(select(RoomType).where(RoomType.id == body.room_type_id, RoomType.hotel_id == hotel.id))).scalar_one_or_none()
    if not rt:
        raise not_found_error("Room type not found.")

    cur = body.arrival
    while cur < body.departure:
        inv = (await db.execute(select(RoomTypeInventory).where(RoomTypeInventory.room_type_id == rt.id, RoomTypeInventory.night == cur).with_for_update())).scalar_one_or_none()
        if not inv or inv.committed + 1 > inv.sellable:
            raise conflict_error("NO_AVAILABILITY", f"No availability on {cur}.")
        inv.committed += 1
        cur += timedelta(days=1)

    guest = (await db.execute(select(Guest).where(Guest.hotel_id == hotel.id, Guest.email == body.email))).scalar_one_or_none()
    if not guest:
        guest = Guest(hotel_id=hotel.id, first_name=body.first_name, last_name=body.last_name, email=body.email, phone_e164=body.phone_e164)
        db.add(guest)
        await db.flush()

    rate_rows = (await db.execute(select(RoomRate).where(RoomRate.rate_plan_id == body.rate_plan_id, RoomRate.room_type_id == rt.id, RoomRate.is_active.is_(True)))).scalars().all()
    rules = [RateRule(r.rate_kind, r.amount, r.valid_from, r.valid_to, tuple(r.weekdays) if r.weekdays else None) for r in rate_rows]
    priced = calculate_stay_pricing(body.arrival, body.departure, rules, body.adults, body.children, rt.base_occupancy)
    est_tot = sum((n.net_amount for n in priced), Decimal("0.00"))

    status_val = "HOLD" if body.require_prepayment else "CONFIRMED"
    res = Reservation(
        hotel_id=hotel.id, booking_ref=generate_booking_ref(8), primary_guest_id=guest.id,
        status=status_val, source="WEBSITE", estimated_total=est_tot,
        hold_expires_at=(datetime.now(timezone.utc) + timedelta(minutes=10)) if body.require_prepayment else None,
    )
    db.add(res)
    await db.flush()
    rr = ReservationRoom(hotel_id=hotel.id, reservation_id=res.id, room_type_id=rt.id, rate_plan_id=body.rate_plan_id, arrival=body.arrival, departure=body.departure, adults=body.adults, children=body.children, status=status_val, estimated_line_total=est_tot)
    db.add(rr)
    await db.flush()
    for n in priced:
        db.add(ReservationRoomNight(reservation_room_id=rr.id, night=n.night, rate_amount=n.base_rate))
    await db.commit()
    return {"id": str(res.id), "booking_ref": res.booking_ref, "status": status_val, "estimated_total": str(est_tot)}


@router.post("/portal/payments/webhook")
async def portal_gateway_webhook(
    body: PortalGatewayWebhookBody,
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Signed idempotent gateway callback confirming or releasing hold reservation (FR-PORTAL-008, AT-PORTAL-02, TS-04)."""
    expected_sig = hmac.new(settings.PAYMENT_GATEWAY_WEBHOOK_SECRET.encode("utf-8"), f"{body.event_id}:{body.booking_ref}:{body.status}".encode("utf-8"), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(body.signature, expected_sig):
        raise forbidden_error("Invalid gateway webhook signature.")

    res = (await db.execute(select(Reservation).where(Reservation.booking_ref == body.booking_ref).with_for_update())).scalar_one_or_none()
    if not res:
        raise not_found_error("Reservation not found.")

    # Idempotency check by event_id
    dup_pay = (await db.execute(select(Payment).where(Payment.idempotency_key == body.event_id))).scalar_one_or_none()
    if dup_pay:
        return {"ok": True, "idempotent_replay": True, "status": res.status}

    if body.status == "PAID":
        hotel = (await db.execute(select(Hotel).where(Hotel.id == res.hotel_id))).scalar_one()
        rcpt = await next_document_number(db, hotel.id, "RCPT", hotel.business_date.year, "RCPT")
        db.add(Payment(hotel_id=hotel.id, receipt_number=rcpt, method="CARD_TERMINAL", tendered_currency="USD", tendered_amount=body.amount, exchange_rate_value=Decimal("1.000000"), base_amount=body.amount, reference=body.gateway_reference, reservation_id=res.id, business_date=hotel.business_date, is_deposit=True, idempotency_key=body.event_id))
        res.status = "GUARANTEED"
        for rr in res.rooms:
            rr.status = "GUARANTEED"
    else:
        # Payment failed -> cancel hold & release inventory (AT-PORTAL-02)
        if res.status == "HOLD":
            res.status = "CANCELLED"
            res.cancel_reason = "Online payment failed"
            for rr in res.rooms:
                rr.status = "CANCELLED"
                cur = rr.arrival
                while cur < rr.departure:
                    inv = (await db.execute(select(RoomTypeInventory).where(RoomTypeInventory.room_type_id == rr.room_type_id, RoomTypeInventory.night == cur).with_for_update())).scalar_one_or_none()
                    if inv and inv.committed > 0:
                        inv.committed -= 1
                    cur += timedelta(days=1)

    await db.commit()
    return {"ok": True, "status": res.status}


@router.get("/portal/me/reservations")
async def portal_my_reservations(
    current: CurrentUser = Depends(require_permission("portal", "view")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    guest = (await db.execute(select(Guest).where(Guest.portal_user_id == current.user.id))).scalar_one_or_none()
    if not guest:
        return {"items": []}
    rows = (await db.execute(select(Reservation).where(Reservation.primary_guest_id == guest.id).order_by(Reservation.created_at.desc()))).scalars().all()
    return {"items": [{"id": str(r.id), "booking_ref": r.booking_ref, "status": r.status, "estimated_total": str(r.estimated_total)} for r in rows]}


@router.get("/portal/me/reservations/{reservation_id}")
async def portal_get_my_reservation(
    reservation_id: uuid.UUID,
    current: CurrentUser = Depends(require_permission("portal", "view")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Own data only; returns 404 for another guest's reservation (AT-PORTAL-01)."""
    guest = (await db.execute(select(Guest).where(Guest.portal_user_id == current.user.id))).scalar_one_or_none()
    if not guest:
        raise not_found_error("Reservation not found.")
    res = (await db.execute(select(Reservation).where(Reservation.id == reservation_id, Reservation.primary_guest_id == guest.id))).scalar_one_or_none()
    if not res:
        raise not_found_error("Reservation not found.")
    return {"id": str(res.id), "booking_ref": res.booking_ref, "status": res.status, "estimated_total": str(res.estimated_total)}


# --- SYSTEM HEALTH & BACKUP STATUS (Phase 2 & 5) ---
@router.get("/system/health")
async def system_health(
    current: CurrentUser = Depends(require_permission("settings", "view")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    rooms_cnt = (await db.execute(select(func.count()).select_from(Room).where(Room.hotel_id == current.hotel_id))).scalar_one() if False else 0
    from app.models.rooms import Room as Rm
    rooms_cnt = (await db.execute(select(func.count()).select_from(Rm).where(Rm.hotel_id == current.hotel_id))).scalar_one()
    res_cnt = (await db.execute(select(func.count()).select_from(Reservation).where(Reservation.hotel_id == current.hotel_id))).scalar_one()
    guests_cnt = (await db.execute(select(func.count()).select_from(Guest).where(Guest.hotel_id == current.hotel_id))).scalar_one()
    audit_cnt = (await db.execute(select(func.count()).select_from(AuditLog))).scalar_one()

    backup_dir = Path(settings.BACKUP_DIR)
    backups: list[dict[str, Any]] = []
    if backup_dir.exists():
        for p in sorted(backup_dir.glob("*.dump.gz"), key=lambda x: x.stat().st_mtime, reverse=True)[:10]:
            st = p.stat()
            backups.append({"filename": p.name, "size_bytes": st.st_size, "modified_at": datetime.fromtimestamp(st.st_mtime, tz=timezone.utc).isoformat()})

    minio_ok = True
    try:
        storage_service.ensure_bucket()
    except Exception:
        minio_ok = False

    return {
        "database": "OK",
        "minio": "OK" if minio_ok else "DEGRADED",
        "pg_backup": {"status": "OK" if backups else "PENDING", "latest_backups": backups},
        "row_counts": {"rooms": rooms_cnt, "reservations": res_cnt, "guests": guests_cnt, "audit_logs": audit_cnt},
    }
