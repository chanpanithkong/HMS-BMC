from fastapi import APIRouter

from app.api.v1 import (
    auth,
    billing,
    dashboard,
    front_office,
    guests,
    housekeeping_mnt,
    reports_notif_cfg_aud,
    reservations,
    rooms,
    services_inv_exp_staff,
    users_roles,
)

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(users_roles.router)
api_router.include_router(dashboard.router)
api_router.include_router(rooms.router)
api_router.include_router(guests.router)
api_router.include_router(reservations.router)
api_router.include_router(front_office.router)
api_router.include_router(billing.router)
api_router.include_router(housekeeping_mnt.router)
api_router.include_router(services_inv_exp_staff.router)
api_router.include_router(reports_notif_cfg_aud.router)
