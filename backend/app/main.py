from __future__ import annotations

import asyncio
import json
import logging
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi import Depends, FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import or_, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1 import api_router
from app.core.config import get_settings
from app.core.database import AsyncSessionLocal, get_db
from app.core.deps import CurrentUser, get_current_user
from app.core.exceptions import AppError, build_problem_response
from app.models.guests_res import Guest, Reservation
from app.models.rooms import Room, RoomTypeInventory
from app.services.seed import seed_database

settings = get_settings()
logger = logging.getLogger("hms_bmc")


async def _housekeeping_loop() -> None:
    """Periodic background housekeeping: release expired tentative/hold reservations (FR-RES-024, FR-PORTAL-006)."""
    while True:
        try:
            async with AsyncSessionLocal() as db:
                now = datetime.now(timezone.utc)
                expired = (
                    await db.execute(
                        select(Reservation).where(
                            ((Reservation.status == "TENTATIVE") & (Reservation.option_expires_at.is_not(None)) & (Reservation.option_expires_at <= now))
                            | ((Reservation.status == "HOLD") & (Reservation.hold_expires_at.is_not(None)) & (Reservation.hold_expires_at <= now))
                        )
                    )
                ).scalars().all()
                for res in expired:
                    old = res.status
                    res.status = "CANCELLED"
                    res.cancel_reason = "Option / checkout hold expired automatically"
                    for rr in res.rooms:
                        rr.status = "CANCELLED"
                        if old == "HOLD":
                            cur = rr.arrival
                            while cur < rr.departure:
                                inv = (
                                    await db.execute(
                                        select(RoomTypeInventory)
                                        .where(RoomTypeInventory.room_type_id == rr.room_type_id, RoomTypeInventory.night == cur)
                                        .with_for_update()
                                    )
                                ).scalar_one_or_none()
                                if inv and inv.committed > 0:
                                    inv.committed -= 1
                                cur += timedelta(days=1)
                if expired:
                    await db.commit()
        except Exception as exc:
            logger.warning("Housekeeping loop tick error: %s", exc)
        await asyncio.sleep(60)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Ensure database schema exists or is migrated and idempotently seeded
    try:
        async with AsyncSessionLocal() as db:
            await seed_database(db)
    except Exception as exc:
        logger.warning("Seed skipped or pending migration: %s", exc)

    task = asyncio.create_task(_housekeeping_loop())
    try:
        yield
    finally:
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    openapi_url=f"{settings.API_V1_PREFIX}/openapi.json",
    docs_url=f"{settings.API_V1_PREFIX}/docs",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def request_context_middleware(request: Request, call_next):
    request_id = request.headers.get("X-Request-Id") or str(uuid.uuid4())
    request.state.request_id = request_id
    start = datetime.now(timezone.utc)
    response = await call_next(request)
    elapsed_ms = int((datetime.now(timezone.utc) - start).total_seconds() * 1000)
    response.headers["X-Request-Id"] = request_id
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    if settings.APP_ENV == "production":
        logger.info(
            json.dumps(
                {
                    "ts": start.isoformat(),
                    "request_id": request_id,
                    "method": request.method,
                    "path": request.url.path,
                    "status": response.status_code,
                    "duration_ms": elapsed_ms,
                }
            )
        )
    return response


@app.exception_handler(AppError)
async def handle_app_error(request: Request, exc: AppError) -> JSONResponse:
    return build_problem_response(request, exc)


@app.exception_handler(RequestValidationError)
async def handle_validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
    request_id = getattr(request.state, "request_id", str(uuid.uuid4()))
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "type": "https://hms-bmc.local/errors/validation_error",
            "title": "Validation Error",
            "status": 422,
            "code": "VALIDATION_ERROR",
            "detail": "One or more request fields failed validation.",
            "errors": exc.errors(),
            "request_id": request_id,
        },
    )


@app.exception_handler(Exception)
async def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
    request_id = getattr(request.state, "request_id", str(uuid.uuid4()))
    logger.exception("Unhandled error request_id=%s: %s", request_id, exc)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "type": "https://hms-bmc.local/errors/internal_error",
            "title": "Internal Server Error",
            "status": 500,
            "code": "INTERNAL_ERROR",
            "detail": "An unexpected error occurred. Please quote the request_id to support.",
            "request_id": request_id,
        },
    )


@app.get("/health/live")
async def health_live() -> dict[str, str]:
    return {"status": "alive"}


@app.get("/health/ready")
async def health_ready(db: AsyncSession = Depends(get_db)) -> dict[str, str]:
    await db.execute(text("SELECT 1"))
    return {"status": "ready"}


@app.get(f"{settings.API_V1_PREFIX}/search")
async def global_search(
    q: str = "",
    current: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Global search for Ctrl+K Command Palette (Section 14.1)."""
    term = f"%{q.strip()}%"
    results: list[dict[str, Any]] = []
    if not q.strip():
        return {"items": results}

    if current.can("reservations", "view"):
        res_rows = (
            await db.execute(
                select(Reservation, Guest)
                .join(Guest, Reservation.primary_guest_id == Guest.id)
                .where(
                    Reservation.hotel_id == current.hotel_id,
                    or_(Reservation.booking_ref.ilike(term), Guest.first_name.ilike(term), Guest.last_name.ilike(term)),
                )
                .limit(6)
            )
        ).all()
        for r, g in res_rows:
            results.append({"type": "reservation", "id": str(r.id), "title": f"{r.booking_ref} — {g.first_name} {g.last_name}", "subtitle": r.status, "href": "/reservations"})

    if current.can("guests", "view"):
        g_rows = (
            await db.execute(
                select(Guest)
                .where(
                    Guest.hotel_id == current.hotel_id,
                    Guest.status == "ACTIVE",
                    or_(Guest.first_name.ilike(term), Guest.last_name.ilike(term), Guest.phone_e164.ilike(term)),
                )
                .limit(6)
            )
        ).scalars().all()
        for g in g_rows:
            results.append({"type": "guest", "id": str(g.id), "title": f"{g.first_name} {g.last_name}", "subtitle": g.phone_e164 or g.email or "", "href": "/guests"})

    if current.can("rooms", "view"):
        rm_rows = (
            await db.execute(
                select(Room).where(Room.hotel_id == current.hotel_id, Room.room_number.ilike(term)).limit(6)
            )
        ).scalars().all()
        for rm in rm_rows:
            results.append({"type": "room", "id": str(rm.id), "title": f"Room {rm.room_number}", "subtitle": f"{rm.occupancy_status} · {rm.housekeeping_status}", "href": "/rooms"})

    return {"items": results}


app.include_router(api_router, prefix=settings.API_V1_PREFIX)
