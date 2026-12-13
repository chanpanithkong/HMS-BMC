from __future__ import annotations

import hashlib
import json
import uuid
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from typing import Any

from fastapi import Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import conflict_error
from app.models.base import AuditLog, IdempotencyKey
from app.models.billing import JournalEntry, JournalLine, NumberingSeries

SENSITIVE_AUDIT_KEYS = {
    "password",
    "password_hash",
    "totp_secret",
    "id_number",
    "id_number_enc",
    "id_number_hash",
    "pan",
    "cvv",
}


def mask_sensitive_dict(data: dict[str, Any] | None) -> dict[str, Any] | None:
    if data is None:
        return None
    out: dict[str, Any] = {}
    for k, v in data.items():
        lk = k.lower()
        if any(s in lk for s in SENSITIVE_AUDIT_KEYS):
            if isinstance(v, str) and len(v) > 4:
                out[k] = "••••" + v[-4:]
            else:
                out[k] = "••••"
        elif isinstance(v, dict):
            out[k] = mask_sensitive_dict(v)
        else:
            out[k] = v
    return out


async def record_audit_log(
    db: AsyncSession,
    *,
    hotel_id: uuid.UUID | None,
    actor_user_id: uuid.UUID | None,
    actor_username: str | None,
    action: str,
    entity_type: str,
    entity_id: str | None = None,
    changes: dict[str, Any] | None = None,
    reason: str | None = None,
    request: Request | None = None,
) -> AuditLog:
    """Write immutable audit record in the caller's active DB transaction (FR-AUD-009)."""
    req_id = getattr(request.state, "request_id", None) if request else None
    ip = request.client.host if (request and request.client) else None
    ua = request.headers.get("user-agent", "")[:300] if request else None

    entry = AuditLog(
        hotel_id=hotel_id,
        actor_user_id=actor_user_id,
        actor_username=actor_username,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        changes_json=mask_sensitive_dict(changes),
        reason=reason,
        request_id=req_id,
        ip_address=ip,
        user_agent=ua,
    )
    db.add(entry)
    await db.flush()
    return entry


async def next_document_number(
    db: AsyncSession,
    hotel_id: uuid.UUID,
    doc_type: str,
    year: int | None = None,
    default_prefix: str | None = None,
) -> str:
    """Concurrency-safe sequential numbering using SELECT ... FOR UPDATE (BR-017)."""
    yr = year or datetime.now(timezone.utc).year
    res = await db.execute(
        select(NumberingSeries)
        .where(
            NumberingSeries.hotel_id == hotel_id,
            NumberingSeries.doc_type == doc_type,
            NumberingSeries.year == yr,
        )
        .with_for_update()
    )
    series = res.scalar_one_or_none()
    if not series:
        prefix = default_prefix or doc_type.upper()
        series = NumberingSeries(
            hotel_id=hotel_id,
            doc_type=doc_type,
            year=yr,
            prefix=prefix,
            next_number=1,
            padding=6,
        )
        db.add(series)
        await db.flush()

    seq = series.next_number
    series.next_number += 1
    await db.flush()
    return f"{series.prefix}-{yr}-{seq:0{series.padding}d}"


def hash_request_payload(payload: Any) -> str:
    raw = json.dumps(payload, sort_keys=True, default=str)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


async def check_idempotency(
    db: AsyncSession,
    *,
    key: str | None,
    method: str,
    path: str,
    payload: Any,
) -> tuple[int, dict[str, Any]] | None:
    if not key:
        return None
    req_hash = hash_request_payload(payload)
    now = datetime.now(timezone.utc)
    res = await db.execute(
        select(IdempotencyKey).where(
            IdempotencyKey.key == key,
            IdempotencyKey.method == method,
            IdempotencyKey.path == path,
            IdempotencyKey.expires_at > now,
        )
    )
    existing = res.scalar_one_or_none()
    if not existing:
        return None
    if existing.request_hash != req_hash:
        raise conflict_error(
            "IDEMPOTENCY_KEY_MISMATCH",
            "Idempotency-Key was reused with a different request payload.",
        )
    return (existing.response_status, existing.response_body)


async def save_idempotency(
    db: AsyncSession,
    *,
    hotel_id: uuid.UUID | None,
    user_id: uuid.UUID | None,
    key: str | None,
    method: str,
    path: str,
    payload: Any,
    status_code: int,
    response_body: dict[str, Any],
) -> None:
    if not key:
        return
    rec = IdempotencyKey(
        hotel_id=hotel_id,
        user_id=user_id,
        key=key,
        method=method,
        path=path,
        request_hash=hash_request_payload(payload),
        response_status=status_code,
        response_body=json.loads(json.dumps(response_body, default=str)),
        expires_at=datetime.now(timezone.utc) + timedelta(hours=24),
    )
    db.add(rec)
    await db.flush()


async def post_journal_entry(
    db: AsyncSession,
    *,
    hotel_id: uuid.UUID,
    business_date: date,
    source_type: str,
    source_id: uuid.UUID | None,
    description: str,
    lines: list[tuple[str, str, Decimal, Decimal, str | None]],
) -> JournalEntry:
    """Create balanced double-entry accounting journal entry (sum(debits) == sum(credits))."""
    total_dr = sum((l[2] for l in lines), Decimal("0.00"))
    total_cr = sum((l[3] for l in lines), Decimal("0.00"))
    if total_dr != total_cr:
        raise ValueError(f"Unbalanced journal entry: debit={total_dr} credit={total_cr}")

    entry_num = await next_document_number(db, hotel_id, "JE", business_date.year, "JE")
    entry = JournalEntry(
        hotel_id=hotel_id,
        entry_number=entry_num,
        business_date=business_date,
        source_type=source_type,
        source_id=source_id,
        description=description,
        status="POSTED",
    )
    db.add(entry)
    await db.flush()

    for acc_code, acc_name, dr, cr, memo in lines:
        db.add(
            JournalLine(
                entry_id=entry.id,
                account_code=acc_code,
                account_name=acc_name,
                debit=dr,
                credit=cr,
                memo=memo,
            )
        )
    await db.flush()
    return entry
