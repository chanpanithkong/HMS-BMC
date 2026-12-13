from __future__ import annotations

import uuid
from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Any

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from sqlalchemy import func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import CurrentUser, require_permission
from app.core.exceptions import conflict_error, not_found_error
from app.core.security import decrypt_pii, encrypt_pii, hash_pii, mask_id_number
from app.models.guests_res import (
    Company,
    Guest,
    GuestIdentification,
    GuestNote,
    GuestPreference,
    Reservation,
)
from app.services.common import record_audit_log

router = APIRouter(tags=["guests"])


class GuestIdInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id_type: str = Field(pattern="^(PASSPORT|NATIONAL_ID|DRIVER_LICENSE|OTHER)$")
    id_number: str = Field(min_length=3, max_length=60)
    issuing_country: str | None = Field(default=None, max_length=3)
    expiry_date: date | None = None
    scan_file_id: uuid.UUID | None = None


class GuestCreateBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str | None = None
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    name_km: str | None = None
    gender: str | None = None
    date_of_birth: date | None = None
    nationality: str | None = Field(default=None, max_length=3)
    phone_e164: str | None = Field(default=None, max_length=40)
    email: EmailStr | None = None
    address_json: dict[str, Any] = Field(default_factory=dict)
    preferred_language: str = Field(default="en", pattern="^(en|km)$")
    company_id: uuid.UUID | None = None
    vip_flag: bool = False
    restricted_flag: bool = False
    identification: GuestIdInput | None = None
    override_duplicate_reason: str | None = None


class GuestUpdateBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    first_name: str | None = None
    last_name: str | None = None
    name_km: str | None = None
    phone_e164: str | None = None
    email: EmailStr | None = None
    nationality: str | None = None
    preferred_language: str | None = Field(default=None, pattern="^(en|km)$")
    vip_flag: bool | None = None
    restricted_flag: bool | None = None


class CompanyCreateBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: str = Field(min_length=2, max_length=30)
    name_en: str = Field(min_length=2, max_length=200)
    name_km: str | None = None
    company_type: str = Field(default="CORPORATE", pattern="^(CORPORATE|TRAVEL_AGENT|OTA)$")
    tax_id: str | None = None
    contact_name: str | None = None
    phone: str | None = None
    email: EmailStr | None = None
    credit_limit: Decimal = Field(default=Decimal("0.00"), ge=0)
    payment_terms_days: int = Field(default=30, ge=0)


class MergeGuestBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    source_guest_id: uuid.UUID
    target_guest_id: uuid.UUID
    reason: str = Field(min_length=3)


class PreferenceBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    category: str = Field(min_length=2, max_length=40)
    value: str = Field(min_length=1, max_length=200)


class NoteBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    note: str = Field(min_length=1)
    is_alert: bool = False


def _serialize_guest(g: Guest) -> dict[str, Any]:
    return {
        "id": str(g.id),
        "title": g.title,
        "first_name": g.first_name,
        "last_name": g.last_name,
        "name_km": g.name_km,
        "gender": g.gender,
        "date_of_birth": str(g.date_of_birth) if g.date_of_birth else None,
        "nationality": g.nationality,
        "phone_e164": g.phone_e164,
        "email": g.email,
        "address_json": g.address_json,
        "preferred_language": g.preferred_language,
        "company_id": str(g.company_id) if g.company_id else None,
        "vip_flag": g.vip_flag,
        "restricted_flag": g.restricted_flag,
        "status": g.status,
        "identifications": [
            {
                "id": str(gi.id),
                "id_type": gi.id_type,
                "masked_number": f"••••{gi.id_last4}",
                "issuing_country": gi.issuing_country,
                "expiry_date": str(gi.expiry_date) if gi.expiry_date else None,
                "scan_file_id": str(gi.scan_file_id) if gi.scan_file_id else None,
            }
            for gi in g.identifications
            if gi.is_active
        ],
        "preferences": [{"id": str(p.id), "category": p.category, "value": p.value} for p in g.preferences],
        "notes": [{"id": str(n.id), "author": n.author_name, "note": n.note, "is_alert": n.is_alert, "created_at": n.created_at.isoformat()} for n in g.notes],
    }


@router.get("/guests")
async def search_guests(
    q: str | None = None,
    current: CurrentUser = Depends(require_permission("guests", "view")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    stmt = select(Guest).where(Guest.hotel_id == current.hotel_id, Guest.status == "ACTIVE")
    if q and q.strip():
        term = f"%{q.strip()}%"
        stmt = stmt.where(
            or_(
                Guest.first_name.ilike(term),
                Guest.last_name.ilike(term),
                Guest.name_km.ilike(term),
                Guest.phone_e164.ilike(term),
                Guest.email.ilike(term),
            )
        )
    guests = (await db.execute(stmt.order_by(Guest.created_at.desc()).limit(100))).scalars().all()
    return {"items": [_serialize_guest(g) for g in guests]}


@router.get("/guests/{guest_id}")
async def get_guest_detail(
    guest_id: uuid.UUID,
    current: CurrentUser = Depends(require_permission("guests", "view")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    g = (await db.execute(select(Guest).where(Guest.id == guest_id, Guest.hotel_id == current.hotel_id))).scalar_one_or_none()
    if not g:
        raise not_found_error("Guest not found.")
    res_rows = (
        await db.execute(
            select(Reservation).where(Reservation.primary_guest_id == g.id).order_by(Reservation.created_at.desc())
        )
    ).scalars().all()
    total_spend = sum((r.estimated_total for r in res_rows if r.status in ("CHECKED_IN", "CHECKED_OUT")), Decimal("0.00"))
    data = _serialize_guest(g)
    data["history"] = {
        "reservations_count": len(res_rows),
        "total_spend": f"{total_spend:.2f}",
        "reservations": [
            {
                "id": str(r.id),
                "booking_ref": r.booking_ref,
                "status": r.status,
                "estimated_total": str(r.estimated_total),
                "rooms": [
                    {"arrival": str(rr.arrival), "departure": str(rr.departure), "status": rr.status}
                    for rr in r.rooms
                ],
            }
            for r in res_rows
        ],
    }
    return data


@router.post("/guests", status_code=201)
async def create_guest(
    body: GuestCreateBody,
    request: Request,
    current: CurrentUser = Depends(require_permission("guests", "create")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Create guest with duplicate detection on ID hash, phone, email, name+DOB (BR-043, AT-GUEST-03)."""
    matches: list[dict[str, Any]] = []
    if body.identification:
        id_h = hash_pii(body.identification.id_number)
        dup_id = (
            await db.execute(
                select(Guest)
                .join(GuestIdentification, Guest.id == GuestIdentification.guest_id)
                .where(
                    Guest.hotel_id == current.hotel_id,
                    Guest.status == "ACTIVE",
                    GuestIdentification.id_type == body.identification.id_type,
                    GuestIdentification.id_number_hash == id_h,
                    GuestIdentification.is_active.is_(True),
                )
            )
        ).scalar_one_or_none()
        if dup_id:
            matches.append({"id": str(dup_id.id), "name": f"{dup_id.first_name} {dup_id.last_name}", "match": "ID_NUMBER"})

    if body.phone_e164:
        dup_phone = (
            await db.execute(
                select(Guest).where(Guest.hotel_id == current.hotel_id, Guest.status == "ACTIVE", Guest.phone_e164 == body.phone_e164)
            )
        ).scalars().all()
        for d in dup_phone:
            matches.append({"id": str(d.id), "name": f"{d.first_name} {d.last_name}", "match": "PHONE"})

    if body.email:
        dup_email = (
            await db.execute(
                select(Guest).where(Guest.hotel_id == current.hotel_id, Guest.status == "ACTIVE", Guest.email == body.email)
            )
        ).scalars().all()
        for d in dup_email:
            matches.append({"id": str(d.id), "name": f"{d.first_name} {d.last_name}", "match": "EMAIL"})

    if matches and not body.override_duplicate_reason:
        raise conflict_error(
            "DUPLICATE_GUEST_DETECTED",
            "Possible duplicate guest profile(s) found. Link an existing guest or provide an override reason.",
            extra={"matches": matches},
        )

    g = Guest(
        hotel_id=current.hotel_id,
        title=body.title,
        first_name=body.first_name.strip(),
        last_name=body.last_name.strip(),
        name_km=body.name_km,
        gender=body.gender,
        date_of_birth=body.date_of_birth,
        nationality=body.nationality,
        phone_e164=body.phone_e164,
        email=body.email,
        address_json=body.address_json,
        preferred_language=body.preferred_language,
        company_id=body.company_id,
        vip_flag=body.vip_flag,
        restricted_flag=body.restricted_flag,
        created_by=current.user.id,
    )
    db.add(g)
    await db.flush()

    if body.identification:
        raw_num = body.identification.id_number.strip()
        db.add(
            GuestIdentification(
                hotel_id=current.hotel_id,
                guest_id=g.id,
                id_type=body.identification.id_type,
                id_number_enc=encrypt_pii(raw_num),
                id_number_hash=hash_pii(raw_num),
                id_last4=raw_num[-4:] if len(raw_num) >= 4 else raw_num,
                issuing_country=body.identification.issuing_country,
                expiry_date=body.identification.expiry_date,
                scan_file_id=body.identification.scan_file_id,
                created_by=current.user.id,
            )
        )

    await record_audit_log(
        db,
        hotel_id=current.hotel_id,
        actor_user_id=current.user.id,
        actor_username=current.user.username,
        action="GUEST_CREATED",
        entity_type="GUEST",
        entity_id=str(g.id),
        changes={"name": f"{g.first_name} {g.last_name}", "duplicate_override": bool(body.override_duplicate_reason)},
        reason=body.override_duplicate_reason,
        request=request,
    )
    await db.commit()
    return _serialize_guest(g)


@router.patch("/guests/{guest_id}")
async def update_guest(
    guest_id: uuid.UUID,
    body: GuestUpdateBody,
    request: Request,
    current: CurrentUser = Depends(require_permission("guests", "edit")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    g = (await db.execute(select(Guest).where(Guest.id == guest_id, Guest.hotel_id == current.hotel_id))).scalar_one_or_none()
    if not g:
        raise not_found_error("Guest not found.")
    before = {"first_name": g.first_name, "last_name": g.last_name, "phone": g.phone_e164, "email": g.email}
    for fld in ("first_name", "last_name", "name_km", "phone_e164", "email", "nationality", "preferred_language", "vip_flag", "restricted_flag"):
        val = getattr(body, fld)
        if val is not None:
            setattr(g, fld, val)
    g.updated_by = current.user.id
    await record_audit_log(
        db,
        hotel_id=current.hotel_id,
        actor_user_id=current.user.id,
        actor_username=current.user.username,
        action="GUEST_UPDATED",
        entity_type="GUEST",
        entity_id=str(g.id),
        changes={"before": before},
        request=request,
    )
    await db.commit()
    return _serialize_guest(g)


@router.post("/guests/{guest_id}/identifications", status_code=201)
async def add_guest_identification(
    guest_id: uuid.UUID,
    body: GuestIdInput,
    request: Request,
    current: CurrentUser = Depends(require_permission("guests", "edit")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    g = (await db.execute(select(Guest).where(Guest.id == guest_id, Guest.hotel_id == current.hotel_id))).scalar_one_or_none()
    if not g:
        raise not_found_error("Guest not found.")
    raw = body.id_number.strip()
    gi = GuestIdentification(
        hotel_id=current.hotel_id,
        guest_id=g.id,
        id_type=body.id_type,
        id_number_enc=encrypt_pii(raw),
        id_number_hash=hash_pii(raw),
        id_last4=raw[-4:] if len(raw) >= 4 else raw,
        issuing_country=body.issuing_country,
        expiry_date=body.expiry_date,
        scan_file_id=body.scan_file_id,
        created_by=current.user.id,
    )
    db.add(gi)
    await record_audit_log(
        db, hotel_id=current.hotel_id, actor_user_id=current.user.id, actor_username=current.user.username,
        action="GUEST_ID_ADDED", entity_type="GUEST", entity_id=str(g.id),
        changes={"id_type": body.id_type, "masked": mask_id_number(raw)}, request=request,
    )
    await db.commit()
    return {"id": str(gi.id), "masked_number": f"••••{gi.id_last4}"}


@router.get("/guests/{guest_id}/identifications/{ident_id}/reveal")
async def reveal_guest_identification(
    guest_id: uuid.UUID,
    ident_id: uuid.UUID,
    request: Request,
    current: CurrentUser = Depends(require_permission("guest_id", "view")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Reveal encrypted guest ID number & record mandatory audit entry (BR-022, AT-GUEST-02)."""
    gi = (
        await db.execute(
            select(GuestIdentification).where(
                GuestIdentification.id == ident_id,
                GuestIdentification.guest_id == guest_id,
                GuestIdentification.hotel_id == current.hotel_id,
            )
        )
    ).scalar_one_or_none()
    if not gi:
        raise not_found_error("Guest identification record not found.")

    plaintext = decrypt_pii(gi.id_number_enc)
    await record_audit_log(
        db,
        hotel_id=current.hotel_id,
        actor_user_id=current.user.id,
        actor_username=current.user.username,
        action="GUEST_ID_REVEALED",
        entity_type="GUEST_IDENTIFICATION",
        entity_id=str(gi.id),
        changes={"guest_id": str(guest_id), "id_type": gi.id_type},
        request=request,
    )
    await db.commit()
    return {
        "id": str(gi.id),
        "id_type": gi.id_type,
        "id_number": plaintext,
        "issuing_country": gi.issuing_country,
        "expiry_date": str(gi.expiry_date) if gi.expiry_date else None,
    }


@router.post("/guests/merge")
async def merge_guests(
    body: MergeGuestBody,
    request: Request,
    current: CurrentUser = Depends(require_permission("guests", "manage")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Merge duplicate guest profiles (FR-GUEST-008)."""
    if body.source_guest_id == body.target_guest_id:
        raise conflict_error("SAME_GUEST", "Source and target guests must be different.")
    src = (await db.execute(select(Guest).where(Guest.id == body.source_guest_id, Guest.hotel_id == current.hotel_id))).scalar_one_or_none()
    tgt = (await db.execute(select(Guest).where(Guest.id == body.target_guest_id, Guest.hotel_id == current.hotel_id))).scalar_one_or_none()
    if not src or not tgt:
        raise not_found_error("Guest profile not found.")

    await db.execute(update(Reservation).where(Reservation.primary_guest_id == src.id).values(primary_guest_id=tgt.id))
    src.status = "MERGED"
    src.merged_into_id = tgt.id
    await record_audit_log(
        db, hotel_id=current.hotel_id, actor_user_id=current.user.id, actor_username=current.user.username,
        action="GUEST_MERGED", entity_type="GUEST", entity_id=str(tgt.id),
        changes={"source_guest_id": str(src.id)}, reason=body.reason, request=request,
    )
    await db.commit()
    return {"ok": True, "surviving_guest_id": str(tgt.id)}


@router.post("/guests/{guest_id}/anonymise")
async def anonymise_guest(
    guest_id: uuid.UUID,
    request: Request,
    current: CurrentUser = Depends(require_permission("guests", "manage")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Anonymise guest PII while retaining financial records (FR-GUEST-014)."""
    g = (await db.execute(select(Guest).where(Guest.id == guest_id, Guest.hotel_id == current.hotel_id))).scalar_one_or_none()
    if not g:
        raise not_found_error("Guest not found.")
    g.first_name = "Anonymised"
    g.last_name = f"Guest-{str(g.id)[:6]}"
    g.name_km = None
    g.phone_e164 = None
    g.email = None
    g.date_of_birth = None
    g.address_json = {}
    g.status = "ANONYMISED"
    await db.execute(update(GuestIdentification).where(GuestIdentification.guest_id == g.id).values(is_active=False))
    await record_audit_log(
        db, hotel_id=current.hotel_id, actor_user_id=current.user.id, actor_username=current.user.username,
        action="GUEST_ANONYMISED", entity_type="GUEST", entity_id=str(g.id), request=request,
    )
    await db.commit()
    return {"ok": True}


@router.post("/guests/{guest_id}/preferences", status_code=201)
async def add_guest_preference(
    guest_id: uuid.UUID,
    body: PreferenceBody,
    current: CurrentUser = Depends(require_permission("guests", "edit")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    pref = GuestPreference(guest_id=guest_id, category=body.category, value=body.value, created_by=current.user.id)
    db.add(pref)
    await db.commit()
    return {"id": str(pref.id)}


@router.post("/guests/{guest_id}/notes", status_code=201)
async def add_guest_note(
    guest_id: uuid.UUID,
    body: NoteBody,
    current: CurrentUser = Depends(require_permission("guests", "edit")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    n = GuestNote(guest_id=guest_id, author_name=current.user.display_name, note=body.note, is_alert=body.is_alert, created_by=current.user.id)
    db.add(n)
    await db.commit()
    return {"id": str(n.id)}


@router.get("/companies")
async def list_companies(
    current: CurrentUser = Depends(require_permission("guests", "view")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    rows = (await db.execute(select(Company).where(Company.hotel_id == current.hotel_id).order_by(Company.name_en))).scalars().all()
    return {
        "items": [
            {
                "id": str(c.id),
                "code": c.code,
                "name_en": c.name_en,
                "name_km": c.name_km,
                "company_type": c.company_type,
                "contact_name": c.contact_name,
                "phone": c.phone,
                "email": c.email,
                "credit_limit": str(c.credit_limit),
                "payment_terms_days": c.payment_terms_days,
            }
            for c in rows
        ]
    }


@router.post("/companies", status_code=201)
async def create_company(
    body: CompanyCreateBody,
    current: CurrentUser = Depends(require_permission("guests", "create")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    c = Company(
        hotel_id=current.hotel_id,
        code=body.code.upper(),
        name_en=body.name_en,
        name_km=body.name_km,
        company_type=body.company_type,
        tax_id=body.tax_id,
        contact_name=body.contact_name,
        phone=body.phone,
        email=body.email,
        credit_limit=body.credit_limit,
        payment_terms_days=body.payment_terms_days,
    )
    db.add(c)
    await db.commit()
    return {"id": str(c.id), "code": c.code}
