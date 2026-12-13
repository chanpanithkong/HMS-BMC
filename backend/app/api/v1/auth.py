from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi import APIRouter, Depends, Request, Response, status
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.database import get_db
from app.core.deps import CurrentUser, _build_permissions, get_current_user
from app.core.exceptions import AppError, bad_request_error, forbidden_error
from app.core.security import (
    create_access_token,
    generate_opaque_token,
    generate_totp_secret,
    get_totp_uri,
    hash_password,
    hash_token,
    validate_password_policy,
    verify_password,
    verify_totp_code,
)
from app.models.auth import Hotel, PasswordResetToken, User, UserSession
from app.models.base import AuditLog
from app.services.common import record_audit_log

router = APIRouter(prefix="/auth", tags=["auth"])
settings = get_settings()

# Simple in-memory sliding window rate limiter for login (NFR-SEC-008)
_LOGIN_ATTEMPTS: dict[str, list[datetime]] = {}


def _check_login_rate_limit(ip: str) -> None:
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(minutes=1)
    hits = [t for t in _LOGIN_ATTEMPTS.get(ip, []) if t > cutoff]
    if len(hits) >= settings.RATE_LIMIT_LOGIN_PER_MIN:
        raise AppError(
            status.HTTP_429_TOO_MANY_REQUESTS,
            "RATE_LIMIT_EXCEEDED",
            "Too many login attempts. Please wait one minute and try again.",
        )
    hits.append(now)
    _LOGIN_ATTEMPTS[ip] = hits


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    username: str = Field(min_length=1, max_length=160)
    password: str = Field(min_length=1, max_length=200)
    totp_code: str | None = Field(default=None, max_length=12)


class RefreshRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    refresh_token: str | None = None


class ChangePasswordRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    current_password: str = Field(min_length=1)
    new_password: str = Field(min_length=12, max_length=200)


class ResetRequestBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: EmailStr


class ResetConfirmBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    token: str = Field(min_length=10)
    new_password: str = Field(min_length=12, max_length=200)


class TotpVerifyBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: str = Field(min_length=6, max_length=8)


def _set_auth_cookies(response: Response, access_token: str, refresh_token: str) -> None:
    response.set_cookie(
        key="hms_access_token",
        value=access_token,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        path="/",
    )
    response.set_cookie(
        key="hms_refresh_token",
        value=refresh_token,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 86400,
        path="/",
    )


def _user_profile_payload(user: User, hotel: Hotel | None = None) -> dict[str, Any]:
    role_codes, perms = _build_permissions(user)
    return {
        "id": str(user.id),
        "hotel_id": str(user.hotel_id),
        "username": user.username,
        "email": user.email,
        "display_name": user.display_name,
        "phone": user.phone,
        "language": user.language,
        "realm": user.realm,
        "totp_enabled": user.totp_enabled,
        "roles": sorted(role_codes),
        "permissions": {
            mod: {
                "actions": sorted(g.actions),
                "scope": g.scope,
                "limit_amount": str(g.limit_amount) if g.limit_amount is not None else None,
                "limit_percent": str(g.limit_percent) if g.limit_percent is not None else None,
            }
            for mod, g in perms.items()
        },
        "hotel": (
            {
                "id": str(hotel.id),
                "code": hotel.code,
                "name_en": hotel.name_en,
                "name_km": hotel.name_km,
                "base_currency": hotel.base_currency,
                "business_date": str(hotel.business_date),
                "timezone": hotel.timezone,
            }
            if hotel
            else None
        ),
    }


@router.post("/login")
async def login(
    body: LoginRequest,
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    ip = request.client.host if request.client else "unknown"
    _check_login_rate_limit(ip)

    res = await db.execute(
        select(User).where(
            (User.username == body.username.strip()) | (User.email == body.username.strip())
        )
    )
    user = res.scalar_one_or_none()
    now = datetime.now(timezone.utc)

    if not user:
        await record_audit_log(
            db,
            hotel_id=None,
            actor_user_id=None,
            actor_username=body.username,
            action="LOGIN_FAILED",
            entity_type="USER_SESSION",
            changes={"reason": "unknown_user"},
            request=request,
        )
        await db.commit()
        raise AppError(status.HTTP_401_UNAUTHORIZED, "INVALID_CREDENTIALS", "Invalid username or password.")

    if user.locked_until and user.locked_until > now:
        raise AppError(
            status.HTTP_423_LOCKED,
            "ACCOUNT_LOCKED",
            "Account is temporarily locked due to repeated failed login attempts.",
        )

    if not user.is_active or user.status != "ACTIVE":
        raise AppError(status.HTTP_403_FORBIDDEN, "ACCOUNT_INACTIVE", "User account is inactive.")

    if not verify_password(body.password, user.password_hash):
        user.failed_login_count += 1
        if user.failed_login_count >= settings.MAX_FAILED_LOGINS:
            user.locked_until = now + timedelta(minutes=settings.LOCKOUT_MINUTES)
            await record_audit_log(
                db,
                hotel_id=user.hotel_id,
                actor_user_id=user.id,
                actor_username=user.username,
                action="ACCOUNT_LOCKED",
                entity_type="USER",
                entity_id=str(user.id),
                changes={"failed_attempts": user.failed_login_count},
                request=request,
            )
        else:
            await record_audit_log(
                db,
                hotel_id=user.hotel_id,
                actor_user_id=user.id,
                actor_username=user.username,
                action="LOGIN_FAILED",
                entity_type="USER_SESSION",
                changes={"failed_attempts": user.failed_login_count},
                request=request,
            )
        await db.commit()
        raise AppError(status.HTTP_401_UNAUTHORIZED, "INVALID_CREDENTIALS", "Invalid username or password.")

    if user.totp_enabled:
        if not body.totp_code:
            return {"mfa_required": True, "detail": "TOTP 2FA verification code required."}
        if not user.totp_secret or not verify_totp_code(user.totp_secret, body.totp_code):
            raise AppError(status.HTTP_401_UNAUTHORIZED, "INVALID_TOTP", "Invalid authenticator code.")

    user.failed_login_count = 0
    user.locked_until = None
    user.last_login_at = now

    refresh_plain = generate_opaque_token(32)
    sess = UserSession(
        user_id=user.id,
        family_id=uuid.uuid4(),
        refresh_token_hash=hash_token(refresh_plain),
        ip_address=ip,
        user_agent=request.headers.get("user-agent", "")[:300],
        expires_at=now + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
    )
    db.add(sess)
    await db.flush()

    access_token = create_access_token(str(user.id), str(sess.id), realm=user.realm)
    await record_audit_log(
        db,
        hotel_id=user.hotel_id,
        actor_user_id=user.id,
        actor_username=user.username,
        action="LOGIN_SUCCESS",
        entity_type="USER_SESSION",
        entity_id=str(sess.id),
        request=request,
    )
    hotel = (await db.execute(select(Hotel).where(Hotel.id == user.hotel_id))).scalar_one_or_none()
    await db.commit()

    _set_auth_cookies(response, access_token, refresh_plain)
    return {
        "mfa_required": False,
        "access_token": access_token,
        "refresh_token": refresh_plain,
        "token_type": "bearer",
        "user": _user_profile_payload(user, hotel),
    }


@router.post("/refresh")
async def refresh_session(
    request: Request,
    response: Response,
    body: RefreshRequest | None = None,
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    token = (body.refresh_token if body else None) or request.cookies.get("hms_refresh_token")
    if not token:
        raise AppError(status.HTTP_401_UNAUTHORIZED, "MISSING_REFRESH_TOKEN", "Refresh token missing.")

    t_hash = hash_token(token)
    sess = (await db.execute(select(UserSession).where(UserSession.refresh_token_hash == t_hash))).scalar_one_or_none()
    now = datetime.now(timezone.utc)
    if not sess or sess.revoked_at is not None or sess.expires_at <= now:
        if sess and sess.revoked_at is not None:
            # Refresh token reuse detected -> revoke entire token family
            fam = (await db.execute(select(UserSession).where(UserSession.family_id == sess.family_id))).scalars().all()
            for s in fam:
                s.revoked_at = now
            await db.commit()
        raise AppError(status.HTTP_401_UNAUTHORIZED, "INVALID_REFRESH_TOKEN", "Refresh token invalid or revoked.")

    user = (await db.execute(select(User).where(User.id == sess.user_id))).scalar_one_or_none()
    if not user or not user.is_active or user.status != "ACTIVE":
        raise AppError(status.HTTP_401_UNAUTHORIZED, "ACCOUNT_INACTIVE", "Account inactive.")

    # Rotate refresh token within same family
    sess.revoked_at = now
    new_refresh = generate_opaque_token(32)
    new_sess = UserSession(
        user_id=user.id,
        family_id=sess.family_id,
        refresh_token_hash=hash_token(new_refresh),
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent", "")[:300],
        expires_at=now + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
    )
    db.add(new_sess)
    await db.flush()
    access_token = create_access_token(str(user.id), str(new_sess.id), realm=user.realm)
    await db.commit()

    _set_auth_cookies(response, access_token, new_refresh)
    return {
        "access_token": access_token,
        "refresh_token": new_refresh,
        "token_type": "bearer",
    }


@router.post("/logout")
async def logout(
    request: Request,
    response: Response,
    current: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    sess = (await db.execute(select(UserSession).where(UserSession.id == current.session_id))).scalar_one_or_none()
    if sess and not sess.revoked_at:
        now = datetime.now(timezone.utc)
        # Revoke token family on explicit sign-out
        fam = (await db.execute(select(UserSession).where(UserSession.family_id == sess.family_id))).scalars().all()
        for s in fam:
            s.revoked_at = now
    await record_audit_log(
        db,
        hotel_id=current.hotel_id,
        actor_user_id=current.user.id,
        actor_username=current.user.username,
        action="LOGOUT",
        entity_type="USER_SESSION",
        entity_id=str(current.session_id),
        request=request,
    )
    await db.commit()
    response.delete_cookie("hms_access_token", path="/")
    response.delete_cookie("hms_refresh_token", path="/")
    return {"ok": True}


@router.get("/me")
async def get_me(
    current: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    hotel = (await db.execute(select(Hotel).where(Hotel.id == current.hotel_id))).scalar_one_or_none()
    branches = (await db.execute(select(Hotel).where(Hotel.is_active.is_(True)))).scalars().all()
    payload = _user_profile_payload(current.user, hotel)
    payload["branches"] = [
        {"id": str(b.id), "code": b.code, "name_en": b.name_en, "name_km": b.name_km, "business_date": str(b.business_date)}
        for b in branches
    ]
    return payload


@router.get("/sessions")
async def list_my_sessions(
    current: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    rows = (
        await db.execute(
            select(UserSession)
            .where(UserSession.user_id == current.user.id)
            .order_by(UserSession.created_at.desc())
            .limit(30)
        )
    ).scalars().all()
    return {
        "items": [
            {
                "id": str(s.id),
                "is_current": s.id == current.session_id,
                "ip_address": s.ip_address,
                "user_agent": s.user_agent,
                "created_at": s.created_at.isoformat(),
                "last_seen_at": s.last_seen_at.isoformat(),
                "expires_at": s.expires_at.isoformat(),
                "revoked_at": s.revoked_at.isoformat() if s.revoked_at else None,
            }
            for s in rows
        ]
    }


@router.post("/sessions/{session_id}/revoke")
async def revoke_my_session(
    session_id: uuid.UUID,
    request: Request,
    current: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    sess = (
        await db.execute(
            select(UserSession).where(UserSession.id == session_id, UserSession.user_id == current.user.id)
        )
    ).scalar_one_or_none()
    if not sess:
        raise bad_request_error("SESSION_NOT_FOUND", "Session not found.")
    sess.revoked_at = datetime.now(timezone.utc)
    await record_audit_log(
        db,
        hotel_id=current.hotel_id,
        actor_user_id=current.user.id,
        actor_username=current.user.username,
        action="SESSION_REVOKED",
        entity_type="USER_SESSION",
        entity_id=str(session_id),
        request=request,
    )
    await db.commit()
    return {"ok": True}


@router.get("/login-history")
async def get_login_history(
    current: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    rows = (
        await db.execute(
            select(AuditLog)
            .where(
                AuditLog.actor_user_id == current.user.id,
                AuditLog.action.in_(["LOGIN_SUCCESS", "LOGIN_FAILED", "LOGOUT", "ACCOUNT_LOCKED"]),
            )
            .order_by(AuditLog.occurred_at.desc())
            .limit(30)
        )
    ).scalars().all()
    return {
        "items": [
            {
                "id": r.id,
                "occurred_at": r.occurred_at.isoformat(),
                "action": r.action,
                "ip_address": r.ip_address,
                "user_agent": r.user_agent,
            }
            for r in rows
        ]
    }


@router.post("/password/change")
async def change_password(
    body: ChangePasswordRequest,
    request: Request,
    current: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    if not verify_password(body.current_password, current.user.password_hash):
        raise bad_request_error("INVALID_PASSWORD", "Current password is incorrect.")
    errs = validate_password_policy(body.new_password)
    if errs:
        raise bad_request_error("WEAK_PASSWORD", " ".join(errs))

    current.user.password_hash = hash_password(body.new_password)
    # Revoke other active sessions (NFR-SEC-004)
    now = datetime.now(timezone.utc)
    other_sessions = (
        await db.execute(
            select(UserSession).where(
                UserSession.user_id == current.user.id,
                UserSession.id != current.session_id,
                UserSession.revoked_at.is_(None),
            )
        )
    ).scalars().all()
    for s in other_sessions:
        s.revoked_at = now

    await record_audit_log(
        db,
        hotel_id=current.hotel_id,
        actor_user_id=current.user.id,
        actor_username=current.user.username,
        action="PASSWORD_CHANGED",
        entity_type="USER",
        entity_id=str(current.user.id),
        request=request,
    )
    await db.commit()
    return {"ok": True}


@router.post("/password/reset-request")
async def password_reset_request(
    body: ResetRequestBody,
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Generic response preventing account enumeration (NFR-SEC-004)."""
    user = (await db.execute(select(User).where(User.email == body.email))).scalar_one_or_none()
    if user and user.is_active:
        plain = generate_opaque_token(24)
        db.add(
            PasswordResetToken(
                user_id=user.id,
                token_hash=hash_token(plain),
                expires_at=datetime.now(timezone.utc) + timedelta(minutes=30),
            )
        )
        await db.commit()
    return {"ok": True, "message": "If an account exists for that email, a reset link has been issued."}


@router.post("/password/reset")
async def password_reset_confirm(
    body: ResetConfirmBody,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    t_hash = hash_token(body.token)
    now = datetime.now(timezone.utc)
    rec = (
        await db.execute(
            select(PasswordResetToken).where(
                PasswordResetToken.token_hash == t_hash,
                PasswordResetToken.used_at.is_(None),
                PasswordResetToken.expires_at > now,
            )
        )
    ).scalar_one_or_none()
    if not rec:
        raise bad_request_error("INVALID_RESET_TOKEN", "Password reset token is invalid or expired.")
    errs = validate_password_policy(body.new_password)
    if errs:
        raise bad_request_error("WEAK_PASSWORD", " ".join(errs))
    user = (await db.execute(select(User).where(User.id == rec.user_id))).scalar_one()
    user.password_hash = hash_password(body.new_password)
    rec.used_at = now
    sessions = (await db.execute(select(UserSession).where(UserSession.user_id == user.id, UserSession.revoked_at.is_(None)))).scalars().all()
    for s in sessions:
        s.revoked_at = now
    await record_audit_log(
        db,
        hotel_id=user.hotel_id,
        actor_user_id=user.id,
        actor_username=user.username,
        action="PASSWORD_RESET",
        entity_type="USER",
        entity_id=str(user.id),
        request=request,
    )
    await db.commit()
    return {"ok": True}


@router.post("/2fa/setup")
async def setup_2fa(
    current: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    secret = generate_totp_secret()
    current.user.totp_secret = secret
    await db.commit()
    uri = get_totp_uri(secret, current.user.username)
    return {"secret": secret, "provisioning_uri": uri}


@router.post("/2fa/enable")
async def enable_2fa(
    body: TotpVerifyBody,
    request: Request,
    current: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    if not current.user.totp_secret or not verify_totp_code(current.user.totp_secret, body.code):
        raise bad_request_error("INVALID_TOTP", "Invalid authenticator code.")
    current.user.totp_enabled = True
    await record_audit_log(
        db,
        hotel_id=current.hotel_id,
        actor_user_id=current.user.id,
        actor_username=current.user.username,
        action="MFA_ENABLED",
        entity_type="USER",
        entity_id=str(current.user.id),
        request=request,
    )
    await db.commit()
    return {"ok": True, "totp_enabled": True}


@router.post("/2fa/disable")
async def disable_2fa(
    body: TotpVerifyBody,
    request: Request,
    current: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    if not current.user.totp_secret or not verify_totp_code(current.user.totp_secret, body.code):
        raise bad_request_error("INVALID_TOTP", "Invalid authenticator code.")
    current.user.totp_enabled = False
    current.user.totp_secret = None
    await record_audit_log(
        db,
        hotel_id=current.hotel_id,
        actor_user_id=current.user.id,
        actor_username=current.user.username,
        action="MFA_DISABLED",
        entity_type="USER",
        entity_id=str(current.user.id),
        request=request,
    )
    await db.commit()
    return {"ok": True, "totp_enabled": False}
