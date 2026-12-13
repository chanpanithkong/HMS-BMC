from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Callable

from fastapi import Cookie, Depends, Header, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.database import get_db
from app.core.exceptions import AppError, forbidden_error
from app.core.security import decode_access_token
from app.models.auth import Hotel, User, UserSession

settings = get_settings()
bearer_scheme = HTTPBearer(auto_error=False)


@dataclass
class PermissionGrant:
    actions: set[str] = field(default_factory=set)
    scope: str | None = None
    limit_amount: Decimal | None = None
    limit_percent: Decimal | None = None


@dataclass
class CurrentUser:
    user: User
    hotel_id: uuid.UUID
    session_id: uuid.UUID
    role_codes: set[str]
    permissions: dict[str, PermissionGrant]
    realm: str

    def can(self, module: str, action: str) -> bool:
        if "SYSADMIN" in self.role_codes and module in {"users", "roles", "settings", "audit", "dashboard"}:
            # SYSADMIN still honors explicit role matrix if customized, check matrix
            pass
        grant = self.permissions.get(module)
        if not grant:
            return False
        return action in grant.actions or "manage" in grant.actions

    def scope_for(self, module: str) -> str | None:
        grant = self.permissions.get(module)
        return grant.scope if grant else None

    def limit_amount_for(self, module: str) -> Decimal | None:
        grant = self.permissions.get(module)
        return grant.limit_amount if grant else None

    def limit_percent_for(self, module: str) -> Decimal | None:
        grant = self.permissions.get(module)
        return grant.limit_percent if grant else None


def _build_permissions(user: User) -> tuple[set[str], dict[str, PermissionGrant]]:
    role_codes: set[str] = set()
    perms: dict[str, PermissionGrant] = {}
    for role in user.roles:
        if not role.is_active:
            continue
        role_codes.add(role.code)
        for rp in role.role_permissions:
            mod = rp.permission.module
            act = rp.permission.action
            grant = perms.setdefault(mod, PermissionGrant())
            grant.actions.add(act)
            if rp.scope and not grant.scope:
                grant.scope = rp.scope
            if rp.limit_amount is not None:
                if grant.limit_amount is None or rp.limit_amount > grant.limit_amount:
                    grant.limit_amount = rp.limit_amount
            if rp.limit_percent is not None:
                if grant.limit_percent is None or rp.limit_percent > grant.limit_percent:
                    grant.limit_percent = rp.limit_percent
    return role_codes, perms


async def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    access_cookie: str | None = Cookie(default=None, alias="hms_access_token"),
    x_hotel_id: str | None = Header(default=None, alias="X-Hotel-Id"),
    db: AsyncSession = Depends(get_db),
) -> CurrentUser:
    token = credentials.credentials if credentials else access_cookie
    if not token:
        raise AppError(
            status.HTTP_401_UNAUTHORIZED,
            "UNAUTHORIZED",
            "Authentication credentials were not provided.",
        )

    try:
        payload = decode_access_token(token)
        user_id = uuid.UUID(str(payload["sub"]))
        session_id = uuid.UUID(str(payload["sid"]))
    except Exception as exc:
        raise AppError(
            status.HTTP_401_UNAUTHORIZED,
            "INVALID_TOKEN",
            "Session token is invalid or expired.",
        ) from exc

    sess_res = await db.execute(select(UserSession).where(UserSession.id == session_id))
    sess = sess_res.scalar_one_or_none()
    now = datetime.now(timezone.utc)
    if not sess or sess.revoked_at is not None or sess.expires_at <= now:
        raise AppError(
            status.HTTP_401_UNAUTHORIZED,
            "SESSION_REVOKED",
            "Session has been revoked or expired.",
        )

    # Idle timeout & absolute lifetime check (NFR-SEC-005)
    idle_limit = timedelta(minutes=settings.IDLE_TIMEOUT_MINUTES)
    abs_limit = timedelta(hours=settings.ABSOLUTE_SESSION_HOURS)
    if now - sess.last_seen_at > idle_limit or now - sess.created_at > abs_limit:
        sess.revoked_at = now
        await db.commit()
        raise AppError(
            status.HTTP_401_UNAUTHORIZED,
            "SESSION_EXPIRED",
            "Session expired due to inactivity or maximum lifetime.",
        )

    user_res = await db.execute(select(User).where(User.id == user_id))
    user = user_res.scalar_one_or_none()
    if not user or not user.is_active or user.status != "ACTIVE":
        raise AppError(
            status.HTTP_401_UNAUTHORIZED,
            "ACCOUNT_INACTIVE",
            "User account is inactive or locked.",
        )

    sess.last_seen_at = now

    role_codes, permissions = _build_permissions(user)

    hotel_id = user.hotel_id
    if x_hotel_id and ("OWNER" in role_codes or "SYSADMIN" in role_codes):
        try:
            candidate = uuid.UUID(x_hotel_id)
            h_res = await db.execute(select(Hotel.id).where(Hotel.id == candidate, Hotel.is_active.is_(True)))
            if h_res.scalar_one_or_none():
                hotel_id = candidate
        except ValueError:
            pass

    request.state.user_id = user.id
    request.state.username = user.username
    request.state.hotel_id = hotel_id

    return CurrentUser(
        user=user,
        hotel_id=hotel_id,
        session_id=session_id,
        role_codes=role_codes,
        permissions=permissions,
        realm=user.realm,
    )


def require_permission(module: str, action: str) -> Callable[..., CurrentUser]:
    async def _checker(current: CurrentUser = Depends(get_current_user)) -> CurrentUser:
        if not current.can(module, action):
            raise forbidden_error(
                f"Missing required permission: {module}.{action}",
                code="PERMISSION_DENIED",
            )
        return current

    return _checker


def require_staff(current: CurrentUser = Depends(get_current_user)) -> CurrentUser:
    if current.realm != "staff":
        raise forbidden_error("Staff account required.", code="STAFF_ONLY")
    return current
