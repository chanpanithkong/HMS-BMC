from __future__ import annotations

import uuid
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import CurrentUser, require_permission
from app.core.exceptions import (
    bad_request_error,
    business_rule_error,
    conflict_error,
    not_found_error,
)
from app.core.rbac import MODULES
from app.core.security import hash_password, validate_password_policy
from app.models.auth import Permission, Role, RolePermission, User, UserRole, UserSession
from app.models.base import ApprovalRequest
from app.services.common import record_audit_log

router = APIRouter(tags=["users_roles"])


class UserCreateBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    username: str = Field(min_length=3, max_length=80)
    email: EmailStr
    display_name: str = Field(min_length=1, max_length=160)
    phone: str | None = Field(default=None, max_length=40)
    language: str = Field(default="en", pattern="^(en|km)$")
    password: str = Field(min_length=12, max_length=200)
    role_ids: list[uuid.UUID] = Field(min_length=1)
    assigned_outlet_ids: list[str] = Field(default_factory=list)


class UserUpdateBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    display_name: str | None = Field(default=None, max_length=160)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, max_length=40)
    language: str | None = Field(default=None, pattern="^(en|km)$")
    assigned_outlet_ids: list[str] | None = None


class AssignRolesBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    role_ids: list[uuid.UUID] = Field(min_length=1)


class RoleCreateBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: str = Field(min_length=2, max_length=30)
    name_en: str = Field(min_length=2, max_length=120)
    name_km: str | None = None
    description: str | None = None
    mfa_required: bool = False
    copy_from_role_id: uuid.UUID | None = None


class RolePermItem(BaseModel):
    model_config = ConfigDict(extra="forbid")
    module: str
    action: str
    scope: str | None = None
    limit_amount: Decimal | None = None
    limit_percent: Decimal | None = None


class UpdateRolePermissionsBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    permissions: list[RolePermItem]


@router.get("/users")
async def list_users(
    current: CurrentUser = Depends(require_permission("users", "view")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    users = (
        await db.execute(select(User).where(User.hotel_id == current.hotel_id).order_by(User.username))
    ).scalars().all()
    return {
        "items": [
            {
                "id": str(u.id),
                "username": u.username,
                "email": u.email,
                "display_name": u.display_name,
                "phone": u.phone,
                "language": u.language,
                "realm": u.realm,
                "status": u.status,
                "is_active": u.is_active,
                "totp_enabled": u.totp_enabled,
                "failed_login_count": u.failed_login_count,
                "locked_until": u.locked_until.isoformat() if u.locked_until else None,
                "roles": [{"id": str(r.id), "code": r.code, "name_en": r.name_en, "name_km": r.name_km} for r in u.roles],
                "assigned_outlet_ids": u.assigned_outlet_ids,
                "last_login_at": u.last_login_at.isoformat() if u.last_login_at else None,
            }
            for u in users
        ]
    }


@router.post("/users", status_code=201)
async def create_user(
    body: UserCreateBody,
    request: Request,
    current: CurrentUser = Depends(require_permission("users", "create")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    errs = validate_password_policy(body.password)
    if errs:
        raise bad_request_error("WEAK_PASSWORD", " ".join(errs))

    exists = (
        await db.execute(
            select(User).where((User.username == body.username) | (User.email == body.email))
        )
    ).scalar_one_or_none()
    if exists:
        raise conflict_error("USER_EXISTS", "Username or email already exists.")

    u = User(
        hotel_id=current.hotel_id,
        username=body.username.strip(),
        email=body.email,
        display_name=body.display_name,
        phone=body.phone,
        language=body.language,
        password_hash=hash_password(body.password),
        realm="staff",
        status="ACTIVE",
        is_active=True,
        assigned_outlet_ids=body.assigned_outlet_ids,
        created_by=current.user.id,
    )
    db.add(u)
    await db.flush()

    for rid in body.role_ids:
        db.add(UserRole(user_id=u.id, role_id=rid, assigned_by=current.user.id))

    await record_audit_log(
        db,
        hotel_id=current.hotel_id,
        actor_user_id=current.user.id,
        actor_username=current.user.username,
        action="USER_CREATED",
        entity_type="USER",
        entity_id=str(u.id),
        changes={"username": u.username, "role_ids": [str(r) for r in body.role_ids]},
        request=request,
    )
    await db.commit()
    return {"id": str(u.id), "username": u.username}


@router.patch("/users/{user_id}")
async def update_user(
    user_id: uuid.UUID,
    body: UserUpdateBody,
    request: Request,
    current: CurrentUser = Depends(require_permission("users", "edit")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    u = (await db.execute(select(User).where(User.id == user_id, User.hotel_id == current.hotel_id))).scalar_one_or_none()
    if not u:
        raise not_found_error("User not found.")
    before = {"display_name": u.display_name, "email": u.email, "phone": u.phone, "language": u.language}
    if body.display_name is not None:
        u.display_name = body.display_name
    if body.email is not None:
        u.email = body.email
    if body.phone is not None:
        u.phone = body.phone
    if body.language is not None:
        u.language = body.language
    if body.assigned_outlet_ids is not None:
        u.assigned_outlet_ids = body.assigned_outlet_ids
    u.updated_by = current.user.id
    await record_audit_log(
        db,
        hotel_id=current.hotel_id,
        actor_user_id=current.user.id,
        actor_username=current.user.username,
        action="USER_UPDATED",
        entity_type="USER",
        entity_id=str(u.id),
        changes={"before": before, "after": {"display_name": u.display_name, "email": u.email}},
        request=request,
    )
    await db.commit()
    return {"ok": True}


@router.put("/users/{user_id}/roles")
async def assign_user_roles(
    user_id: uuid.UUID,
    body: AssignRolesBody,
    request: Request,
    current: CurrentUser = Depends(require_permission("users", "edit")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Prevent self role assignment (FR-USER-009, BR-037, AT-USER-03)."""
    if user_id == current.user.id:
        await record_audit_log(
            db,
            hotel_id=current.hotel_id,
            actor_user_id=current.user.id,
            actor_username=current.user.username,
            action="SELF_ROLE_ASSIGNMENT_BLOCKED",
            entity_type="USER",
            entity_id=str(user_id),
            request=request,
        )
        await db.commit()
        raise business_rule_error("BR-037", "Users cannot assign roles or permissions to themselves.", "SELF_ASSIGNMENT_FORBIDDEN")

    u = (await db.execute(select(User).where(User.id == user_id, User.hotel_id == current.hotel_id))).scalar_one_or_none()
    if not u:
        raise not_found_error("User not found.")

    old_roles = [r.code for r in u.roles]
    await db.execute(delete(UserRole).where(UserRole.user_id == u.id))
    for rid in body.role_ids:
        db.add(UserRole(user_id=u.id, role_id=rid, assigned_by=current.user.id))
    await db.flush()

    await record_audit_log(
        db,
        hotel_id=current.hotel_id,
        actor_user_id=current.user.id,
        actor_username=current.user.username,
        action="USER_ROLES_UPDATED",
        entity_type="USER",
        entity_id=str(u.id),
        changes={"before_roles": old_roles, "new_role_ids": [str(x) for x in body.role_ids]},
        request=request,
    )
    await db.commit()
    return {"ok": True}


@router.post("/users/{user_id}/deactivate")
async def deactivate_user(
    user_id: uuid.UUID,
    request: Request,
    current: CurrentUser = Depends(require_permission("users", "void")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Deactivate user & revoke all active sessions immediately; protect last SYSADMIN (FR-USER-004, FR-USER-016)."""
    u = (await db.execute(select(User).where(User.id == user_id, User.hotel_id == current.hotel_id))).scalar_one_or_none()
    if not u:
        raise not_found_error("User not found.")

    if any(r.code == "SYSADMIN" for r in u.roles):
        active_sysadmins = (
            await db.execute(
                select(func.count(func.distinct(User.id)))
                .join(UserRole, User.id == UserRole.user_id)
                .join(Role, UserRole.role_id == Role.id)
                .where(
                    User.hotel_id == current.hotel_id,
                    User.is_active.is_(True),
                    User.status == "ACTIVE",
                    Role.code == "SYSADMIN",
                )
            )
        ).scalar_one()
        if active_sysadmins <= 1:
            raise business_rule_error("FR-USER-016", "Cannot deactivate the last active System Administrator.")

    u.is_active = False
    u.status = "INACTIVE"
    now = datetime.now(timezone.utc)
    sessions = (
        await db.execute(select(UserSession).where(UserSession.user_id == u.id, UserSession.revoked_at.is_(None)))
    ).scalars().all()
    for s in sessions:
        s.revoked_at = now

    await record_audit_log(
        db,
        hotel_id=current.hotel_id,
        actor_user_id=current.user.id,
        actor_username=current.user.username,
        action="USER_DEACTIVATED",
        entity_type="USER",
        entity_id=str(u.id),
        changes={"revoked_sessions": len(sessions)},
        request=request,
    )
    await db.commit()
    return {"ok": True, "revoked_sessions": len(sessions)}


@router.post("/users/{user_id}/activate")
async def activate_user(
    user_id: uuid.UUID,
    request: Request,
    current: CurrentUser = Depends(require_permission("users", "edit")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    u = (await db.execute(select(User).where(User.id == user_id, User.hotel_id == current.hotel_id))).scalar_one_or_none()
    if not u:
        raise not_found_error("User not found.")
    u.is_active = True
    u.status = "ACTIVE"
    u.failed_login_count = 0
    u.locked_until = None
    await record_audit_log(
        db,
        hotel_id=current.hotel_id,
        actor_user_id=current.user.id,
        actor_username=current.user.username,
        action="USER_ACTIVATED",
        entity_type="USER",
        entity_id=str(u.id),
        request=request,
    )
    await db.commit()
    return {"ok": True}


@router.post("/users/{user_id}/unlock")
async def unlock_user(
    user_id: uuid.UUID,
    request: Request,
    current: CurrentUser = Depends(require_permission("users", "edit")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    u = (await db.execute(select(User).where(User.id == user_id, User.hotel_id == current.hotel_id))).scalar_one_or_none()
    if not u:
        raise not_found_error("User not found.")
    u.failed_login_count = 0
    u.locked_until = None
    await record_audit_log(
        db,
        hotel_id=current.hotel_id,
        actor_user_id=current.user.id,
        actor_username=current.user.username,
        action="USER_UNLOCKED",
        entity_type="USER",
        entity_id=str(u.id),
        request=request,
    )
    await db.commit()
    return {"ok": True}


@router.get("/permissions")
async def list_permissions(
    current: CurrentUser = Depends(require_permission("roles", "view")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    perms = (await db.execute(select(Permission).order_by(Permission.module, Permission.action))).scalars().all()
    return {
        "modules": [
            {"code": m.code, "domain": m.domain, "label": m.label, "actions": list(m.actions)}
            for m in MODULES
        ],
        "items": [
            {"id": str(p.id), "code": p.code, "module": p.module, "action": p.action, "description": p.description}
            for p in perms
        ],
    }


@router.get("/roles")
async def list_roles(
    current: CurrentUser = Depends(require_permission("roles", "view")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    roles = (
        await db.execute(select(Role).where(Role.hotel_id == current.hotel_id).order_by(Role.code))
    ).scalars().all()
    return {
        "items": [
            {
                "id": str(r.id),
                "code": r.code,
                "name_en": r.name_en,
                "name_km": r.name_km,
                "description": r.description,
                "mfa_required": r.mfa_required,
                "is_system": r.is_system,
                "is_active": r.is_active,
                "permissions": [
                    {
                        "module": rp.permission.module,
                        "action": rp.permission.action,
                        "code": rp.permission.code,
                        "scope": rp.scope,
                        "limit_amount": str(rp.limit_amount) if rp.limit_amount is not None else None,
                        "limit_percent": str(rp.limit_percent) if rp.limit_percent is not None else None,
                    }
                    for rp in r.role_permissions
                ],
            }
            for r in roles
        ]
    }


@router.post("/roles", status_code=201)
async def create_role(
    body: RoleCreateBody,
    request: Request,
    current: CurrentUser = Depends(require_permission("roles", "create")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    exists = (
        await db.execute(select(Role).where(Role.hotel_id == current.hotel_id, Role.code == body.code.upper()))
    ).scalar_one_or_none()
    if exists:
        raise conflict_error("ROLE_EXISTS", "Role code already exists.")

    role = Role(
        hotel_id=current.hotel_id,
        code=body.code.upper(),
        name_en=body.name_en,
        name_km=body.name_km,
        description=body.description,
        mfa_required=body.mfa_required,
        is_system=False,
    )
    db.add(role)
    await db.flush()

    if body.copy_from_role_id:
        src = (
            await db.execute(select(Role).where(Role.id == body.copy_from_role_id, Role.hotel_id == current.hotel_id))
        ).scalar_one_or_none()
        if src:
            for rp in src.role_permissions:
                db.add(
                    RolePermission(
                        role_id=role.id,
                        permission_id=rp.permission_id,
                        scope=rp.scope,
                        limit_amount=rp.limit_amount,
                        limit_percent=rp.limit_percent,
                    )
                )

    await record_audit_log(
        db,
        hotel_id=current.hotel_id,
        actor_user_id=current.user.id,
        actor_username=current.user.username,
        action="ROLE_CREATED",
        entity_type="ROLE",
        entity_id=str(role.id),
        changes={"code": role.code},
        request=request,
    )
    await db.commit()
    return {"id": str(role.id), "code": role.code}


@router.put("/roles/{role_id}/permissions")
async def update_role_permissions(
    role_id: uuid.UUID,
    body: UpdateRolePermissionsBody,
    request: Request,
    current: CurrentUser = Depends(require_permission("roles", "edit")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    role = (
        await db.execute(select(Role).where(Role.id == role_id, Role.hotel_id == current.hotel_id))
    ).scalar_one_or_none()
    if not role:
        raise not_found_error("Role not found.")
    if any(r.id == role.id for r in current.user.roles):
        raise business_rule_error("BR-037", "Cannot modify permissions on a role currently assigned to yourself.")

    perms = (await db.execute(select(Permission))).scalars().all()
    perm_by_code = {p.code: p for p in perms}

    await db.execute(delete(RolePermission).where(RolePermission.role_id == role.id))
    for item in body.permissions:
        p = perm_by_code.get(f"{item.module}.{item.action}")
        if p:
            db.add(
                RolePermission(
                    role_id=role.id,
                    permission_id=p.id,
                    scope=item.scope,
                    limit_amount=item.limit_amount,
                    limit_percent=item.limit_percent,
                )
            )
    await record_audit_log(
        db,
        hotel_id=current.hotel_id,
        actor_user_id=current.user.id,
        actor_username=current.user.username,
        action="ROLE_PERMISSIONS_UPDATED",
        entity_type="ROLE",
        entity_id=str(role.id),
        changes={"permission_count": len(body.permissions)},
        request=request,
    )
    await db.commit()
    return {"ok": True}


@router.get("/approvals")
async def list_approvals(
    status_filter: str | None = None,
    current: CurrentUser = Depends(require_permission("dashboard", "view")),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    q = select(ApprovalRequest).where(ApprovalRequest.hotel_id == current.hotel_id)
    if status_filter:
        q = q.where(ApprovalRequest.status == status_filter)
    rows = (await db.execute(q.order_by(ApprovalRequest.created_at.desc()).limit(100))).scalars().all()
    users = {u.id: u.display_name for u in (await db.execute(select(User).where(User.hotel_id == current.hotel_id))).scalars().all()}
    return {
        "items": [
            {
                "id": str(a.id),
                "approval_type": a.approval_type,
                "entity_type": a.entity_type,
                "entity_id": str(a.entity_id),
                "requested_by": str(a.requested_by),
                "requested_by_name": users.get(a.requested_by, "Staff"),
                "approved_by": str(a.approved_by) if a.approved_by else None,
                "approved_by_name": users.get(a.approved_by) if a.approved_by else None,
                "amount": str(a.amount) if a.amount is not None else None,
                "percent": str(a.percent) if a.percent is not None else None,
                "reason": a.reason,
                "status": a.status,
                "created_at": a.created_at.isoformat(),
                "decided_at": a.decided_at.isoformat() if a.decided_at else None,
            }
            for a in rows
        ]
    }
