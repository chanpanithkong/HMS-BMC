from __future__ import annotations

import uuid
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy.dialects.postgresql import Range
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.rbac import DEFAULT_RBAC_MATRIX, MODULES, ROLE_DEFINITIONS
from app.core.security import encrypt_pii, hash_password, hash_pii, mask_id_number
from app.models.auth import (
    Department,
    Employee,
    Hotel,
    Permission,
    Position,
    Role,
    RolePermission,
    StaffShift,
    User,
    UserRole,
)
from app.models.base import AuditLog, DocumentTemplate, HotelSetting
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
    JournalLine,
    NumberingSeries,
    Payment,
    PaymentAllocation,
    PaymentMethod,
    TaxDefinition,
)
from app.models.guests_res import (
    CheckIn,
    Company,
    Group,
    Guest,
    GuestIdentification,
    GuestPreference,
    Reservation,
    ReservationRoom,
    ReservationRoomNight,
    ReservationStatusHistory,
    RoomAssignment,
)
from app.models.operations import (
    Equipment,
    Expense,
    ExpenseCategory,
    HousekeepingTask,
    InventoryCategory,
    InventoryItem,
    InventoryTransaction,
    LostFoundItem,
    MaintenanceWorkOrder,
    Notification,
    NotificationTemplate,
    ServiceCategory,
    ServiceOrder,
    ServiceOrderLine,
    ServiceOutlet,
    ServiceProduct,
    Supplier,
    UnitOfMeasure,
)
from app.models.rooms import (
    Amenity,
    Building,
    ExtraPersonRate,
    Floor,
    Policy,
    RatePlan,
    Room,
    RoomBlock,
    RoomRate,
    RoomType,
    RoomTypeAmenity,
    RoomTypeBed,
    RoomTypeInventory,
)

DEMO_PASSWORD = "HmsBmc@2026!Demo"


async def seed_database(db: AsyncSession) -> None:
    """Idempotently populate permissions, 14 roles, hotel config, catalogs, and sample data."""
    today = date.today()

    # 1. Permissions
    perm_map: dict[str, Permission] = {}
    existing_perms = (await db.execute(select(Permission))).scalars().all()
    for p in existing_perms:
        perm_map[p.code] = p

    for m in MODULES:
        for act in m.actions:
            code = f"{m.code}.{act}"
            if code not in perm_map:
                p = Permission(
                    module=m.code,
                    action=act,
                    code=code,
                    description=f"{m.label} — {act}",
                )
                db.add(p)
                perm_map[code] = p
    await db.flush()

    # 2. Primary Hotel (and secondary branch for multi-property readiness A-01)
    hotel = (await db.execute(select(Hotel).where(Hotel.code == "AHB-REP"))).scalar_one_or_none()
    if hotel is not None:
        return  # Already seeded

    hotel = Hotel(
        code="AHB-REP",
        name_en="Angkor Heritage Boutique Hotel",
        name_km="សណ្ឋាគារ អង្គរ បេតិកភណ្ឌ",
        legal_name_en="Angkor Heritage Hospitality Co., Ltd.",
        legal_name_km="ក្រុមហ៊ុន អង្គរ បេតិកភណ្ឌ ហូស្ពីថាលីធី",
        tax_id="K009-902145678",
        address_en="No. 18 Sivatha Blvd, Svay Dangkum, Siem Reap, Cambodia",
        address_km="ផ្ទះលេខ ១៨ មហាវិថីស៊ីវត្ថា សង្កាត់ស្វាយដង្គំ ក្រុងសៀមរាប",
        phone="+855 63 963 888",
        email="reservations@angkorheritage.example.com",
        website="https://angkorheritage.example.com",
        base_currency="USD",
        enabled_currencies=["USD", "KHR"],
        timezone="Asia/Phnom_Penh",
        business_date=today,
        default_language="en",
        check_in_time="14:00",
        check_out_time="12:00",
        primary_color="#0f766e",
    )
    db.add(hotel)

    branch2 = Hotel(
        code="AHB-PNH",
        name_en="Phnom Penh Riverside Annex",
        name_km="សាខា មាត់ទន្លេ ភ្នំពេញ",
        legal_name_en="Angkor Heritage Hospitality Co., Ltd.",
        address_en="No. 45 Sisowath Quay, Daun Penh, Phnom Penh, Cambodia",
        phone="+855 23 888 777",
        email="pp@angkorheritage.example.com",
        base_currency="USD",
        enabled_currencies=["USD", "KHR"],
        timezone="Asia/Phnom_Penh",
        business_date=today,
        default_language="en",
        check_in_time="14:00",
        check_out_time="12:00",
        primary_color="#0f766e",
    )
    db.add(branch2)
    await db.flush()

    # 3. Roles & RolePermissions for primary hotel
    role_map: dict[str, Role] = {}
    for rdef in ROLE_DEFINITIONS:
        role = Role(
            hotel_id=hotel.id,
            code=rdef.code,
            name_en=rdef.name_en,
            name_km=rdef.name_km,
            description=rdef.description,
            mfa_required=rdef.mfa_required,
            is_system=rdef.is_system,
        )
        db.add(role)
        role_map[rdef.code] = role
    await db.flush()

    for r_code, mods in DEFAULT_RBAC_MATRIX.items():
        role = role_map[r_code]
        for mod, cfg in mods.items():
            actions = cfg.get("actions", [])
            scope = cfg.get("scope")
            lim_amt = cfg.get("limit_amount")
            lim_pct = cfg.get("limit_percent")
            for act in actions:  # type: ignore[attr-defined]
                p_code = f"{mod}.{act}"
                perm = perm_map.get(p_code)
                if perm:
                    db.add(
                        RolePermission(
                            role_id=role.id,
                            permission_id=perm.id,
                            scope=str(scope) if scope else None,
                            limit_amount=Decimal(str(lim_amt)) if lim_amt is not None else None,
                            limit_percent=Decimal(str(lim_pct)) if lim_pct is not None else None,
                        )
                    )
    await db.flush()

    # 4. Departments & Positions
    dept_fo = Department(hotel_id=hotel.id, code="FO", name_en="Front Office", name_km="ផ្នែកទទួលភ្ញៀវ")
    dept_hk = Department(hotel_id=hotel.id, code="HK", name_en="Housekeeping", name_km="ផ្នែកសម្អាតបន្ទប់")
    dept_mnt = Department(hotel_id=hotel.id, code="MNT", name_en="Maintenance & Engineering", name_km="ផ្នែកថែទាំ និងវិស្វកម្ម")
    dept_fb = Department(hotel_id=hotel.id, code="FB", name_en="Food & Beverage", name_km="ផ្នែកភោជនីយដ្ឋាន")
    dept_fin = Department(hotel_id=hotel.id, code="FIN", name_en="Finance & Admin", name_km="ផ្នែកហិរញ្ញវត្ថុ និងរដ្ឋបាល")
    db.add_all([dept_fo, dept_hk, dept_mnt, dept_fb, dept_fin])
    await db.flush()

    pos_gm = Position(hotel_id=hotel.id, department_id=dept_fin.id, code="GM", name_en="General Manager", name_km="អ្នកគ្រប់គ្រងទូទៅ")
    pos_fom = Position(hotel_id=hotel.id, department_id=dept_fo.id, code="FOM", name_en="Front Office Manager", name_km="ប្រធានផ្នែកទទួលភ្ញៀវ")
    pos_rec = Position(hotel_id=hotel.id, department_id=dept_fo.id, code="RECEPT", name_en="Receptionist", name_km="បុគ្គលិកទទួលភ្ញៀវ")
    pos_hk_sup = Position(hotel_id=hotel.id, department_id=dept_hk.id, code="HKSUP", name_en="Housekeeping Supervisor", name_km="ប្រធានផ្នែកសម្អាត")
    pos_hk = Position(hotel_id=hotel.id, department_id=dept_hk.id, code="HK", name_en="Room Attendant", name_km="បុគ្គលិកសម្អាតបន្ទប់")
    pos_tech = Position(hotel_id=hotel.id, department_id=dept_mnt.id, code="TECH", name_en="Maintenance Technician", name_km="ជាងថែទាំ")
    pos_acct = Position(hotel_id=hotel.id, department_id=dept_fin.id, code="ACCT", name_en="Accountant", name_km="គណនេយ្យករ")
    db.add_all([pos_gm, pos_fom, pos_rec, pos_hk_sup, pos_hk, pos_tech, pos_acct])
    await db.flush()

    # 5. Users (all primary roles + guest portal user)
    pwd_hash = hash_password(DEMO_PASSWORD)
    users_spec = [
        ("sysadmin", "sysadmin@hms-bmc.local", "Sokha Chea (SysAdmin)", "SYSADMIN", "staff"),
        ("owner", "owner@hms-bmc.local", "Vannak Sok (Owner)", "OWNER", "staff"),
        ("gm", "gm@hms-bmc.local", "Dara Meas (GM)", "GM", "staff"),
        ("fom", "fom@hms-bmc.local", "Bopha Keo (FOM)", "FOM", "staff"),
        ("recept", "recept@hms-bmc.local", "Sreyneang Lim (Reception)", "RECEPT", "staff"),
        ("resv", "resv@hms-bmc.local", "Rithy Nhem (Reservations)", "RESV", "staff"),
        ("acct", "acct@hms-bmc.local", "Channary Heng (Accountant)", "ACCT", "staff"),
        ("hksup", "hksup@hms-bmc.local", "Sophea Pich (HK Sup)", "HKSUP", "staff"),
        ("hkstaff", "hkstaff@hms-bmc.local", "Malis Prak (HK Staff)", "HKSTAFF", "staff"),
        ("maint", "maint@hms-bmc.local", "Kosal Yin (Maintenance)", "MAINT", "staff"),
        ("svcstaff", "svcstaff@hms-bmc.local", "Nary Tan (Service)", "SVCSTAFF", "staff"),
        ("invoff", "invoff@hms-bmc.local", "Piseth Ouk (Inventory)", "INVOFF", "staff"),
        ("auditor", "auditor@hms-bmc.local", "Khemara Chhim (Auditor)", "AUDITOR", "staff"),
        ("guest_portal", "sophia.martin@example.com", "Sophia Martin", "GUEST", "guest"),
    ]
    user_map: dict[str, User] = {}
    for uname, email, dname, r_code, realm in users_spec:
        u = User(
            hotel_id=hotel.id,
            username=uname,
            email=email,
            display_name=dname,
            phone="+855 12 300 100",
            language="en",
            password_hash=pwd_hash,
            realm=realm,
            status="ACTIVE",
            is_active=True,
        )
        db.add(u)
        user_map[uname] = u
    await db.flush()

    for uname, _, _, r_code, _ in users_spec:
        db.add(UserRole(user_id=user_map[uname].id, role_id=role_map[r_code].id))
    await db.flush()

    # Employees (including employees without user accounts for AT-STAFF-01)
    emp_gm = Employee(hotel_id=hotel.id, employee_number="EMP-0001", first_name="Dara", last_name="Meas", name_km="មាស តារា", phone="+855 12 555 001", department_id=dept_fin.id, position_id=pos_gm.id, start_date=today - timedelta(days=730), status_effective_date=today - timedelta(days=730), user_id=user_map["gm"].id)
    emp_fom = Employee(hotel_id=hotel.id, employee_number="EMP-0002", first_name="Bopha", last_name="Keo", name_km="កែវ បុប្ផា", phone="+855 12 555 002", department_id=dept_fo.id, position_id=pos_fom.id, start_date=today - timedelta(days=500), status_effective_date=today - timedelta(days=500), user_id=user_map["fom"].id)
    emp_rec = Employee(hotel_id=hotel.id, employee_number="EMP-0003", first_name="Sreyneang", last_name="Lim", name_km="លីម ស្រីនាង", phone="+855 12 555 003", department_id=dept_fo.id, position_id=pos_rec.id, start_date=today - timedelta(days=300), status_effective_date=today - timedelta(days=300), user_id=user_map["recept"].id)
    emp_hksup = Employee(hotel_id=hotel.id, employee_number="EMP-0004", first_name="Sophea", last_name="Pich", name_km="ពេជ្រ សុភា", phone="+855 12 555 004", department_id=dept_hk.id, position_id=pos_hk_sup.id, start_date=today - timedelta(days=400), status_effective_date=today - timedelta(days=400), user_id=user_map["hksup"].id)
    emp_hk1 = Employee(hotel_id=hotel.id, employee_number="EMP-0005", first_name="Malis", last_name="Prak", name_km="ប្រាក់ ម្លិះ", phone="+855 12 555 005", department_id=dept_hk.id, position_id=pos_hk.id, start_date=today - timedelta(days=200), status_effective_date=today - timedelta(days=200), user_id=user_map["hkstaff"].id)
    emp_hk2 = Employee(hotel_id=hotel.id, employee_number="EMP-0006", first_name="Dany", last_name="Chann", name_km="ចាន់ ដានី", phone="+855 12 555 006", department_id=dept_hk.id, position_id=pos_hk.id, start_date=today - timedelta(days=120), status_effective_date=today - timedelta(days=120), user_id=None)
    emp_maint = Employee(hotel_id=hotel.id, employee_number="EMP-0007", first_name="Kosal", last_name="Yin", name_km="យិន កុសល", phone="+855 12 555 007", department_id=dept_mnt.id, position_id=pos_tech.id, start_date=today - timedelta(days=350), status_effective_date=today - timedelta(days=350), user_id=user_map["maint"].id)
    db.add_all([emp_gm, emp_fom, emp_rec, emp_hksup, emp_hk1, emp_hk2, emp_maint])
    await db.flush()

    db.add_all([
        StaffShift(hotel_id=hotel.id, employee_id=emp_rec.id, department_id=dept_fo.id, shift_date=today, start_time="07:00", end_time="15:00", notes="Morning Front Desk"),
        StaffShift(hotel_id=hotel.id, employee_id=emp_hk1.id, department_id=dept_hk.id, shift_date=today, start_time="08:00", end_time="16:00", notes="Floor 1-2 Turnaround"),
    ])

    # 6. Buildings, Floors, Amenities, Room Types, 20 Rooms
    bldg_main = Building(hotel_id=hotel.id, code="MAIN", name_en="Main Heritage Wing", name_km="អគារមេ")
    bldg_garden = Building(hotel_id=hotel.id, code="GRDN", name_en="Garden Pavilion", name_km="អគារសួនច្បារ")
    db.add_all([bldg_main, bldg_garden])
    await db.flush()

    f1 = Floor(hotel_id=hotel.id, building_id=bldg_main.id, floor_number=1, name_en="1st Floor", name_km="ជាន់ទី ១")
    f2 = Floor(hotel_id=hotel.id, building_id=bldg_main.id, floor_number=2, name_en="2nd Floor", name_km="ជាន់ទី ២")
    f3 = Floor(hotel_id=hotel.id, building_id=bldg_garden.id, floor_number=1, name_en="Garden Ground", name_km="ជាន់ផ្ទាល់ដី សួនច្បារ")
    db.add_all([f1, f2, f3])
    await db.flush()

    am_wifi = Amenity(hotel_id=hotel.id, code="WIFI", name_en="High-Speed Wi-Fi", name_km="វ៉ាយហ្វាយល្បឿនលឿន")
    am_ac = Amenity(hotel_id=hotel.id, code="AC", name_en="Climate Control A/C", name_km="ម៉ាស៊ីនត្រជាក់")
    am_balc = Amenity(hotel_id=hotel.id, code="BALCONY", name_en="Private Balcony", name_km="យ៉រឯកជន")
    am_tub = Amenity(hotel_id=hotel.id, code="BATHTUB", name_en="Soaking Bathtub", name_km="អាងងូតទឹក")
    db.add_all([am_wifi, am_ac, am_balc, am_tub])
    await db.flush()

    rt_std = RoomType(hotel_id=hotel.id, code="STD", name_en="Superior Room", name_km="បន្ទប់ស្តង់ដារ", category="STANDARD", description_en="Cozy Khmer-inspired room with courtyard view.", description_km="បន្ទប់ស្អាតបែបខ្មែរ មើលឃើញសួនច្បារ", base_occupancy=2, max_adults=2, max_children=1, max_occupancy=3, max_extra_beds=1)
    rt_dlx = RoomType(hotel_id=hotel.id, code="DLX", name_en="Deluxe Pool View", name_km="បន្ទប់ឌីលុច្ស មើលអាងហែលទឹក", category="DELUXE", description_en="Spacious room overlooking the tropical pool.", description_km="បន្ទប់ធំទូលាយ មើលឃើញអាងហែលទឹក", base_occupancy=2, max_adults=3, max_children=2, max_occupancy=4, max_extra_beds=1)
    rt_ste = RoomType(hotel_id=hotel.id, code="STE", name_en="Angkor Heritage Suite", name_km="បន្ទប់ស្វីត អង្គរ", category="SUITE", description_en="Luxury suite with living lounge and soaking tub.", description_km="បន្ទប់ប្រណិត មានបន្ទប់ទទួលភ្ញៀវ និងអាងងូតទឹក", base_occupancy=2, max_adults=4, max_children=2, max_occupancy=5, max_extra_beds=2)
    db.add_all([rt_std, rt_dlx, rt_ste])
    await db.flush()

    db.add_all([
        RoomTypeBed(room_type_id=rt_std.id, bed_type="Queen", quantity=1),
        RoomTypeBed(room_type_id=rt_dlx.id, bed_type="King", quantity=1),
        RoomTypeBed(room_type_id=rt_ste.id, bed_type="King + Sofa Bed", quantity=1),
        RoomTypeAmenity(room_type_id=rt_std.id, amenity_id=am_wifi.id),
        RoomTypeAmenity(room_type_id=rt_std.id, amenity_id=am_ac.id),
        RoomTypeAmenity(room_type_id=rt_dlx.id, amenity_id=am_wifi.id),
        RoomTypeAmenity(room_type_id=rt_dlx.id, amenity_id=am_ac.id),
        RoomTypeAmenity(room_type_id=rt_dlx.id, amenity_id=am_balc.id),
        RoomTypeAmenity(room_type_id=rt_ste.id, amenity_id=am_wifi.id),
        RoomTypeAmenity(room_type_id=rt_ste.id, amenity_id=am_ac.id),
        RoomTypeAmenity(room_type_id=rt_ste.id, amenity_id=am_balc.id),
        RoomTypeAmenity(room_type_id=rt_ste.id, amenity_id=am_tub.id),
    ])

    rooms_list: list[Room] = []
    # 8 STD (101-108), 8 DLX (201-208), 4 STE (301-304)
    for i in range(1, 9):
        rooms_list.append(Room(hotel_id=hotel.id, room_number=f"10{i}", room_type_id=rt_std.id, floor_id=f1.id, housekeeping_status="CLEAN" if i != 2 else "DIRTY", features={"view": "Courtyard", "non_smoking": True}))
    for i in range(1, 9):
        hk_s = "INSPECTED" if i in (1, 2, 3, 4) else ("DIRTY" if i == 5 else "CLEAN")
        rooms_list.append(Room(hotel_id=hotel.id, room_number=f"20{i}", room_type_id=rt_dlx.id, floor_id=f2.id, housekeeping_status=hk_s, features={"view": "Pool", "balcony": True}))
    for i in range(1, 5):
        rooms_list.append(Room(hotel_id=hotel.id, room_number=f"30{i}", room_type_id=rt_ste.id, floor_id=f3.id, housekeeping_status="INSPECTED", features={"view": "Garden", "tub": True}))
    db.add_all(rooms_list)
    await db.flush()
    room_by_num = {r.room_number: r for r in rooms_list}

    # 7. Policies & Rate Plans
    pol_cancel = Policy(hotel_id=hotel.id, policy_type="CANCELLATION", code="CXL_7D", name_en="Free Cancellation 7 Days", name_km="លុបចោលឥតគិតថ្លៃ ៧ ថ្ងៃមុន", rules_json={"free_days_before": 7, "late_fee_percent": 50})
    pol_dep = Policy(hotel_id=hotel.id, policy_type="DEPOSIT", code="DEP_1N", name_en="First Night Deposit", name_km="ប្រាក់កក់យប់ដំបូង", rules_json={"type": "FIRST_NIGHT"})
    pol_noshow = Policy(hotel_id=hotel.id, policy_type="NO_SHOW", code="NS_1N", name_en="1 Night No-Show Fee", name_km="គិតថ្លៃ ១ យប់ពេលមិនមក", rules_json={"fee_nights": 1})
    pol_el = Policy(hotel_id=hotel.id, policy_type="EARLY_LATE", code="EL_STD", name_en="Standard Early/Late Policy", name_km="គោលការណ៍ចូលមុន និងចេញយឺត", rules_json={"early_checkin_before": "11:00", "early_fee_percent": 30, "late_checkout_after": "14:00", "late_fee_percent": 50})
    db.add_all([pol_cancel, pol_dep, pol_noshow, pol_el])
    await db.flush()

    rp_bar = RatePlan(hotel_id=hotel.id, code="BAR", name_en="Best Available Rate", name_km="តម្លៃស្តង់ដារ", currency="USD", meal_plan="ROOM_ONLY", cancellation_policy_id=pol_cancel.id, deposit_policy_id=pol_dep.id, is_public=True)
    rp_bb = RatePlan(hotel_id=hotel.id, code="BB", name_en="Bed & Breakfast", name_km="បន្ទប់ និងអាហារពេលព្រឹក", currency="USD", meal_plan="BREAKFAST", cancellation_policy_id=pol_cancel.id, deposit_policy_id=pol_dep.id, is_public=True)
    rp_corp = RatePlan(hotel_id=hotel.id, code="CORP", name_en="Corporate Preferred", name_km="តម្លៃក្រុមហ៊ុន", currency="USD", meal_plan="BREAKFAST", cancellation_policy_id=pol_cancel.id, is_public=False)
    db.add_all([rp_bar, rp_bb, rp_corp])
    await db.flush()

    # Standard, Weekend, Season, Special rates
    rates = [
        RoomRate(hotel_id=hotel.id, rate_plan_id=rp_bar.id, room_type_id=rt_std.id, rate_kind="STANDARD", amount=Decimal("45.00"), label="Standard Base"),
        RoomRate(hotel_id=hotel.id, rate_plan_id=rp_bar.id, room_type_id=rt_std.id, rate_kind="WEEKEND", weekdays=[4, 5], amount=Decimal("55.00"), label="Weekend Fri/Sat"),
        RoomRate(hotel_id=hotel.id, rate_plan_id=rp_bar.id, room_type_id=rt_dlx.id, rate_kind="STANDARD", amount=Decimal("65.00"), label="Deluxe Base"),
        RoomRate(hotel_id=hotel.id, rate_plan_id=rp_bar.id, room_type_id=rt_dlx.id, rate_kind="WEEKEND", weekdays=[4, 5], amount=Decimal("75.00"), label="Deluxe Weekend"),
        RoomRate(hotel_id=hotel.id, rate_plan_id=rp_bar.id, room_type_id=rt_ste.id, rate_kind="STANDARD", amount=Decimal("120.00"), label="Suite Base"),
        RoomRate(hotel_id=hotel.id, rate_plan_id=rp_bb.id, room_type_id=rt_std.id, rate_kind="STANDARD", amount=Decimal("55.00"), label="Standard B&B"),
        RoomRate(hotel_id=hotel.id, rate_plan_id=rp_bb.id, room_type_id=rt_dlx.id, rate_kind="STANDARD", amount=Decimal("78.00"), label="Deluxe B&B"),
        RoomRate(hotel_id=hotel.id, rate_plan_id=rp_bb.id, room_type_id=rt_ste.id, rate_kind="STANDARD", amount=Decimal("140.00"), label="Suite B&B"),
        RoomRate(hotel_id=hotel.id, rate_plan_id=rp_corp.id, room_type_id=rt_dlx.id, rate_kind="STANDARD", amount=Decimal("58.00"), label="Corporate Deluxe"),
    ]
    db.add_all(rates)
    db.add_all([
        ExtraPersonRate(hotel_id=hotel.id, rate_plan_id=rp_bar.id, room_type_id=rt_std.id, adult_rate=Decimal("10.00"), child_rate=Decimal("5.00")),
        ExtraPersonRate(hotel_id=hotel.id, rate_plan_id=rp_bar.id, room_type_id=rt_dlx.id, adult_rate=Decimal("15.00"), child_rate=Decimal("8.00")),
        ExtraPersonRate(hotel_id=hotel.id, rate_plan_id=rp_bar.id, room_type_id=rt_ste.id, adult_rate=Decimal("20.00"), child_rate=Decimal("10.00")),
    ])

    # 8. Seed 120-day room_type_inventory (8 STD, 8 DLX, 4 STE)
    counts = {rt_std.id: 8, rt_dlx.id: 8, rt_ste.id: 4}
    for offset in range(-7, 120):
        n = today + timedelta(days=offset)
        for rt_id, cnt in counts.items():
            db.add(RoomTypeInventory(room_type_id=rt_id, night=n, hotel_id=hotel.id, sellable=cnt, committed=0, overbook_limit=0))
    await db.flush()

    # 9. Exchange rates, Taxes, Payment Methods, Numbering Series
    ex_khr = ExchangeRate(hotel_id=hotel.id, from_currency="USD", to_currency="KHR", rate=Decimal("4100.000000"), source="NBC Reference (Illustrative)", is_used=True)
    db.add(ex_khr)

    tax_svc = TaxDefinition(hotel_id=hotel.id, code="SVC_10", name_en="Service Charge (10%)", name_km="ថ្លៃសេវាកម្ម ១០%", rate=Decimal("0.1000"), is_inclusive=False, applies_to=["ROOM", "EXTRA_PERSON", "F&B", "SPA", "LAUNDRY"], calc_order=1, compound_on=[], effective_from=date(2025, 1, 1))
    tax_vat = TaxDefinition(hotel_id=hotel.id, code="VAT_10", name_en="VAT (10% Compounding)", name_km="អាករលើតម្លៃបន្ថែម ១០%", rate=Decimal("0.1000"), is_inclusive=False, applies_to=["ROOM", "EXTRA_PERSON", "F&B", "SPA", "LAUNDRY", "MINIBAR"], calc_order=2, compound_on=["SVC_10"], effective_from=date(2025, 1, 1))
    db.add_all([tax_svc, tax_vat])

    pm_cash = PaymentMethod(hotel_id=hotel.id, code="CASH", name_en="Cash (USD / KHR)", name_km="សាច់ប្រាក់", requires_reference=False, is_cash=True)
    pm_bank = PaymentMethod(hotel_id=hotel.id, code="BANK_TRANSFER", name_en="Bank Transfer (ABA / ACLEDA)", name_km="ផ្ទេរប្រាក់តាមធនាគារ", requires_reference=True)
    pm_qr = PaymentMethod(hotel_id=hotel.id, code="KHQR", name_en="KHQR / Mobile Wallet", name_km="KHQR / កាបូបអេឡិចត្រូនិក", requires_reference=True)
    pm_card = PaymentMethod(hotel_id=hotel.id, code="CARD_TERMINAL", name_en="Card Terminal", name_km="កាតធនាគារ", requires_reference=True, is_card_terminal=True)
    pm_ar = PaymentMethod(hotel_id=hotel.id, code="COMPANY_AR", name_en="Company / AR Account", name_km="គណនីក្រុមហ៊ុន", requires_reference=True)
    db.add_all([pm_cash, pm_bank, pm_qr, pm_card, pm_ar])

    yr = today.year
    for dt_code, pref in [("FOL", "FOL"), ("INV", "INV"), ("CN", "CN"), ("RCPT", "RCPT"), ("REF", "REF"), ("WO", "WO"), ("SVC", "SVC"), ("PR", "PR"), ("PO", "PO"), ("GR", "GR"), ("EXP", "EXP"), ("JE", "JE")]:
        db.add(NumberingSeries(hotel_id=hotel.id, doc_type=dt_code, year=yr, prefix=pref, next_number=100, padding=6))
    await db.flush()

    # 10. Companies & Guests (with encrypted IDs)
    comp1 = Company(hotel_id=hotel.id, code="MEKO-TOURS", name_en="Mekong Discovery Tours", name_km="មេគង្គ ឌីស្កាវើរី ធួរ", company_type="TRAVEL_AGENT", contact_name="Dara Pich", phone="+855 23 222 444", email="accounts@mekongtours.example.com", credit_limit=Decimal("10000.00"))
    db.add(comp1)
    await db.flush()
    db.add(ArAccount(hotel_id=hotel.id, company_id=comp1.id, account_number="AR-MEKO-001"))

    g1 = Guest(hotel_id=hotel.id, title="Ms", first_name="Sophia", last_name="Martin", gender="FEMALE", date_of_birth=date(1990, 5, 14), nationality="FR", phone_e164="+33612345678", email="sophia.martin@example.com", preferred_language="en", vip_flag=True, portal_user_id=user_map["guest_portal"].id)
    g2 = Guest(hotel_id=hotel.id, title="Mr", first_name="Sokhom", last_name="Chan", name_km="ចាន់ សុខុម", gender="MALE", date_of_birth=date(1985, 8, 22), nationality="KH", phone_e164="+85512345678", email="sokhom.chan@example.com", preferred_language="km", company_id=comp1.id)
    g3 = Guest(hotel_id=hotel.id, title="Mr", first_name="Kenji", last_name="Tanaka", gender="MALE", date_of_birth=date(1982, 11, 3), nationality="JP", phone_e164="+819012345678", email="kenji.t@example.com", preferred_language="en")
    db.add_all([g1, g2, g3])
    await db.flush()

    db.add_all([
        GuestIdentification(hotel_id=hotel.id, guest_id=g1.id, id_type="PASSPORT", id_number_enc=encrypt_pii("FR99887766"), id_number_hash=hash_pii("FR99887766"), id_last4="7766", issuing_country="FR", expiry_date=today + timedelta(days=900)),
        GuestIdentification(hotel_id=hotel.id, guest_id=g2.id, id_type="NATIONAL_ID", id_number_enc=encrypt_pii("010885544"), id_number_hash=hash_pii("010885544"), id_last4="5544", issuing_country="KH", expiry_date=today + timedelta(days=1200)),
        GuestPreference(guest_id=g1.id, category="PILLOW", value="Hypoallergenic Feather-Free"),
        GuestPreference(guest_id=g1.id, category="ROOM", value="High floor away from elevator"),
    ])

    # 11. Sample In-House Stay (Room 201), Arrival Today (Room 202), Future Booking (Room 301), and OOO Block (Room 108)
    # In-House Stay: yesterday -> +2 days
    arr_inhouse = today - timedelta(days=1)
    dep_inhouse = today + timedelta(days=2)
    res1 = Reservation(hotel_id=hotel.id, booking_ref="K7Q4M2XT", primary_guest_id=g1.id, status="CHECKED_IN", source="WEBSITE", market_segment="LEISURE", estimated_total=Decimal("235.95"))
    db.add(res1)
    await db.flush()
    rr1 = ReservationRoom(hotel_id=hotel.id, reservation_id=res1.id, room_type_id=rt_dlx.id, rate_plan_id=rp_bar.id, arrival=arr_inhouse, departure=dep_inhouse, adults=2, children=0, status="CHECKED_IN", estimated_line_total=Decimal("195.00"))
    db.add(rr1)
    await db.flush()

    room201 = room_by_num["201"]
    room201.occupancy_status = "OCCUPIED"
    db.add(RoomAssignment(hotel_id=hotel.id, reservation_room_id=rr1.id, room_id=room201.id, stay_range=Range(arr_inhouse, dep_inhouse, bounds="[)"), is_active=True))
    db.add(CheckIn(hotel_id=hotel.id, reservation_room_id=rr1.id, room_id=room201.id, checked_in_by=user_map["recept"].id))

    for off in range(3):
        n_date = arr_inhouse + timedelta(days=off)
        db.add(ReservationRoomNight(reservation_room_id=rr1.id, night=n_date, rate_amount=Decimal("65.00")))
        inv_row = (await db.execute(select(RoomTypeInventory).where(RoomTypeInventory.room_type_id == rt_dlx.id, RoomTypeInventory.night == n_date))).scalar_one()
        inv_row.committed += 1

    # Folio + charges + deposit payment + journal entry for in-house guest
    fol1 = Folio(hotel_id=hotel.id, folio_number="FOL-2026-000001", folio_type="GUEST", reservation_id=res1.id, reservation_room_id=rr1.id, guest_id=g1.id, status="OPEN")
    db.add(fol1)
    await db.flush()

    chg1 = FolioCharge(hotel_id=hotel.id, folio_id=fol1.id, charge_code="ROOM", category="ROOM", description=f"Room 201 Nightly Charge ({arr_inhouse})", business_date=arr_inhouse, quantity=Decimal("1.000"), unit_price=Decimal("65.00"), discount_amount=Decimal("0.00"), net_amount=Decimal("65.00"), tax_amount=Decimal("13.65"), gross_amount=Decimal("78.65"))
    db.add(chg1)
    await db.flush()
    db.add_all([
        ChargeTax(charge_id=chg1.id, tax_definition_id=tax_svc.id, tax_code="SVC_10", tax_name="Service Charge (10%)", rate=Decimal("0.1000"), base_amount=Decimal("65.00"), tax_amount=Decimal("6.50")),
        ChargeTax(charge_id=chg1.id, tax_definition_id=tax_vat.id, tax_code="VAT_10", tax_name="VAT (10% Compounding)", rate=Decimal("0.1000"), base_amount=Decimal("71.50"), tax_amount=Decimal("7.15")),
    ])

    shift1 = CashierShift(hotel_id=hotel.id, user_id=user_map["recept"].id, business_date=today, opening_float={"USD": "200.00", "KHR": "400000"}, status="OPEN")
    db.add(shift1)
    await db.flush()

    pay1 = Payment(hotel_id=hotel.id, receipt_number="RCPT-2026-000001", method="BANK_TRANSFER", tendered_currency="USD", tendered_amount=Decimal("50.00"), exchange_rate_value=Decimal("1.000000"), base_amount=Decimal("50.00"), reference="ABA-889120", reservation_id=res1.id, folio_id=fol1.id, shift_id=shift1.id, business_date=today, is_deposit=True)
    db.add(pay1)
    await db.flush()
    db.add(PaymentAllocation(payment_id=pay1.id, folio_id=fol1.id, amount=Decimal("50.00")))

    # Balanced Journal Entries
    je1 = JournalEntry(hotel_id=hotel.id, entry_number="JE-2026-000001", business_date=arr_inhouse, source_type="FOLIO_CHARGE", source_id=chg1.id, description="Room Revenue & Taxes — Room 201")
    db.add(je1)
    await db.flush()
    db.add_all([
        JournalLine(entry_id=je1.id, account_code="1100", account_name="Guest Ledger Receivable", debit=Decimal("78.65"), credit=Decimal("0.00")),
        JournalLine(entry_id=je1.id, account_code="4000", account_name="Room Revenue", debit=Decimal("0.00"), credit=Decimal("65.00")),
        JournalLine(entry_id=je1.id, account_code="2110", account_name="Service Charge Payable", debit=Decimal("0.00"), credit=Decimal("6.50")),
        JournalLine(entry_id=je1.id, account_code="2120", account_name="VAT Payable", debit=Decimal("0.00"), credit=Decimal("7.15")),
    ])

    je2 = JournalEntry(hotel_id=hotel.id, entry_number="JE-2026-000002", business_date=today, source_type="PAYMENT", source_id=pay1.id, description="Deposit Collected — ABA-889120")
    db.add(je2)
    await db.flush()
    db.add_all([
        JournalLine(entry_id=je2.id, account_code="1020", account_name="Bank — ABA Settlement", debit=Decimal("50.00"), credit=Decimal("0.00")),
        JournalLine(entry_id=je2.id, account_code="1100", account_name="Guest Ledger Receivable", debit=Decimal("0.00"), credit=Decimal("50.00")),
    ])

    # Arrival Today (Confirmed, assigned to Room 202 Inspected)
    res2 = Reservation(hotel_id=hotel.id, booking_ref="M9P3W8LN", primary_guest_id=g2.id, company_id=comp1.id, status="CONFIRMED", source="CORPORATE", market_segment="CORPORATE", estimated_total=Decimal("130.00"))
    db.add(res2)
    await db.flush()
    rr2 = ReservationRoom(hotel_id=hotel.id, reservation_id=res2.id, room_type_id=rt_dlx.id, rate_plan_id=rp_corp.id, arrival=today, departure=today + timedelta(days=2), adults=1, children=0, status="CONFIRMED", estimated_line_total=Decimal("116.00"))
    db.add(rr2)
    await db.flush()
    db.add(RoomAssignment(hotel_id=hotel.id, reservation_room_id=rr2.id, room_id=room_by_num["202"].id, stay_range=Range(today, today + timedelta(days=2), bounds="[)"), is_active=True))
    for off in range(2):
        n_date = today + timedelta(days=off)
        db.add(ReservationRoomNight(reservation_room_id=rr2.id, night=n_date, rate_amount=Decimal("58.00")))
        inv_row = (await db.execute(select(RoomTypeInventory).where(RoomTypeInventory.room_type_id == rt_dlx.id, RoomTypeInventory.night == n_date))).scalar_one()
        inv_row.committed += 1

    # Future booking unassigned
    res3 = Reservation(hotel_id=hotel.id, booking_ref="T4R6H2VK", primary_guest_id=g3.id, status="GUARANTEED", source="PHONE", market_segment="LEISURE", estimated_total=Decimal("240.00"))
    db.add(res3)
    await db.flush()
    rr3 = ReservationRoom(hotel_id=hotel.id, reservation_id=res3.id, room_type_id=rt_ste.id, rate_plan_id=rp_bar.id, arrival=today + timedelta(days=2), departure=today + timedelta(days=4), adults=2, children=1, status="GUARANTEED", estimated_line_total=Decimal("240.00"))
    db.add(rr3)
    await db.flush()
    for off in range(2, 4):
        n_date = today + timedelta(days=off)
        db.add(ReservationRoomNight(reservation_room_id=rr3.id, night=n_date, rate_amount=Decimal("120.00")))
        inv_row = (await db.execute(select(RoomTypeInventory).where(RoomTypeInventory.room_type_id == rt_ste.id, RoomTypeInventory.night == n_date))).scalar_one()
        inv_row.committed += 1

    # 12. Maintenance Work Order & OOO Block on Room 108
    room108 = room_by_num["108"]
    room108.inventory_status = "OOO"
    wo1 = MaintenanceWorkOrder(hotel_id=hotel.id, work_order_number="WO-2026-000001", room_id=room108.id, location="Room 108", category="HVAC", priority="HIGH", status="IN_PROGRESS", title="Split A/C Compressor Replacement", description="Cooling coil pressure drop detected; compressor replacement scheduled.", assigned_to_employee_id=emp_maint.id, due_date=today + timedelta(days=2), labour_cost=Decimal("45.00"))
    db.add(wo1)
    await db.flush()
    db.add(RoomBlock(hotel_id=hotel.id, room_id=room108.id, block_type="OOO", start_date=today, end_date=today + timedelta(days=3), block_range=Range(today, today + timedelta(days=3), bounds="[)"), reason="A/C compressor replacement", work_order_id=wo1.id, status="ACTIVE"))
    for off in range(3):
        inv_row = (await db.execute(select(RoomTypeInventory).where(RoomTypeInventory.room_type_id == rt_std.id, RoomTypeInventory.night == today + timedelta(days=off)))).scalar_one()
        inv_row.sellable -= 1

    # 13. Housekeeping Tasks & Lost/Found
    db.add_all([
        HousekeepingTask(hotel_id=hotel.id, room_id=room_by_num["102"].id, task_type="DEPARTURE", priority="HIGH", business_date=today, status="PENDING", assigned_to_employee_id=emp_hk1.id, notes="Checkout deep clean"),
        HousekeepingTask(hotel_id=hotel.id, room_id=room_by_num["205"].id, task_type="DEPARTURE", priority="NORMAL", business_date=today, status="IN_PROGRESS", assigned_to_employee_id=emp_hk2.id, started_at=datetime.now(timezone.utc) - timedelta(minutes=20)),
        HousekeepingTask(hotel_id=hotel.id, room_id=room201.id, task_type="STAYOVER", priority="NORMAL", business_date=today, status="PENDING", assigned_to_employee_id=emp_hk1.id),
        LostFoundItem(hotel_id=hotel.id, room_id=room_by_num["102"].id, found_date=today, finder_name="Malis Prak", description="Silver wristwatch on bedside table", storage_location="Front Desk Safe Box B"),
    ])

    # 14. Service Outlets, Products, and Sample Order
    out_rest = ServiceOutlet(hotel_id=hotel.id, code="REST", outlet_type="RESTAURANT", name_en="Banyan Lotus Restaurant", name_km="ភោជនីយដ្ឋាន ផ្កាឈូក")
    out_spa = ServiceOutlet(hotel_id=hotel.id, code="SPA", outlet_type="SPA", name_en="Apsara Heritage Spa", name_km="ស្ប៉ា អប្សរា")
    out_laundry = ServiceOutlet(hotel_id=hotel.id, code="LAUNDRY", outlet_type="LAUNDRY", name_en="Guest Laundry", name_km="សេវាបោកអ៊ុត")
    db.add_all([out_rest, out_spa, out_laundry])
    await db.flush()

    p_amok = ServiceProduct(hotel_id=hotel.id, outlet_id=out_rest.id, code="FB-AMOK", name_en="Royal Fish Amok", name_km="អាម៉ុកត្រី", unit="DISH", price=Decimal("12.00"), tax_category="F&B")
    p_loklak = ServiceProduct(hotel_id=hotel.id, outlet_id=out_rest.id, code="FB-LOKLAK", name_en="Kampot Pepper Beef Lok Lak", name_km="ឡុកឡាក់សាច់គោម្រេចកំពត", unit="DISH", price=Decimal("14.00"), tax_category="F&B")
    p_spa = ServiceProduct(hotel_id=hotel.id, outlet_id=out_spa.id, code="SPA-60", name_en="Khmer Herbal Massage (60m)", name_km="ម៉ាស្សាឱសថបុរាណ ៦០នាទី", unit="SESSION", price=Decimal("35.00"), tax_category="SPA")
    p_lnd = ServiceProduct(hotel_id=hotel.id, outlet_id=out_laundry.id, code="LND-SHIRT", name_en="Shirt Press & Wash", name_km="បោកអ៊ុតអាវ", unit="PC", price=Decimal("3.50"), tax_category="LAUNDRY")
    db.add_all([p_amok, p_loklak, p_spa, p_lnd])
    await db.flush()

    # 15. Inventory & Expenses
    inv_cat = InventoryCategory(hotel_id=hotel.id, code="AMENITIES", name_en="Guest Room Amenities", name_km="សម្ភារៈបន្ទប់ភ្ញៀវ")
    inv_cat_mnt = InventoryCategory(hotel_id=hotel.id, code="SPARES", name_en="Engineering Spare Parts", name_km="គ្រឿងបន្លាស់ថែទាំ")
    db.add_all([inv_cat, inv_cat_mnt])
    await db.flush()
    db.add_all([
        UnitOfMeasure(hotel_id=hotel.id, code="PCS", name_en="Pieces", name_km="គ្រឿង"),
        UnitOfMeasure(hotel_id=hotel.id, code="BOX", name_en="Box (12 pcs)", name_km="ប្រអប់ (១២)", base_unit_code="PCS", conversion_factor=Decimal("12.0000")),
    ])
    sup1 = Supplier(hotel_id=hotel.id, code="SUP-PP", name="Phnom Penh Hospitality Supply Co.", contact_name="Rattanak Sok", phone="+855 23 444 999", payment_terms="Net 30")
    db.add(sup1)
    await db.flush()

    it1 = InventoryItem(hotel_id=hotel.id, category_id=inv_cat.id, sku="AMN-TOOTH", barcode="885000100001", name_en="Bamboo Toothbrush Kit", name_km="ឈុតច្រាសដុសធ្មេញឫស្សី", unit_code="PCS", reorder_level=Decimal("100.000"), qty_on_hand=Decimal("240.000"), avg_unit_cost=Decimal("0.4500"))
    it2 = InventoryItem(hotel_id=hotel.id, category_id=inv_cat.id, sku="AMN-SOAP", barcode="885000100002", name_en="Lemongrass Artisan Soap", name_km="សាប៊ូស្លឹកគ្រៃ", unit_code="PCS", reorder_level=Decimal("80.000"), qty_on_hand=Decimal("45.000"), avg_unit_cost=Decimal("0.8500"))
    it3 = InventoryItem(hotel_id=hotel.id, category_id=inv_cat_mnt.id, sku="MNT-CAP45", barcode="885000200001", name_en="A/C Run Capacitor 45uF", name_km="កុងដង់សាទ័រម៉ាស៊ីនត្រជាក់", unit_code="PCS", reorder_level=Decimal("5.000"), qty_on_hand=Decimal("12.000"), avg_unit_cost=Decimal("14.5000"))
    db.add_all([it1, it2, it3])
    await db.flush()

    exp_cat_util = ExpenseCategory(hotel_id=hotel.id, code="UTIL", name_en="Electricity & Water", name_km="អគ្គិសនី និងទឹកស្អាត")
    exp_cat_sup = ExpenseCategory(hotel_id=hotel.id, code="SUPP", name_en="Operating Supplies", name_km="សម្ភារៈប្រតិបត្តិការ")
    db.add_all([exp_cat_util, exp_cat_sup])
    await db.flush()

    db.add(
        Expense(
            hotel_id=hotel.id,
            expense_number="EXP-2026-000001",
            category_id=exp_cat_util.id,
            expense_date=today - timedelta(days=1),
            description="Monthly EDC Electricity Bill",
            payee="Electricite du Cambodge",
            payment_method="BANK_TRANSFER",
            reference="EDC-SR-202611",
            currency="USD",
            amount=Decimal("640.00"),
            exchange_rate_value=Decimal("1.000000"),
            base_amount=Decimal("640.00"),
            status="APPROVED",
            requested_by=user_map["acct"].id,
            approved_by=user_map["gm"].id,
        )
    )

    # 16. Notifications & Templates & Settings
    db.add_all([
        NotificationTemplate(hotel_id=hotel.id, event_code="RES_CONFIRMED", channel="EMAIL", language="en", subject="Booking Confirmed: {{booking_ref}}", body_template="Dear {{guest_name}}, your stay ({{arrival}} to {{departure}}) is confirmed."),
        NotificationTemplate(hotel_id=hotel.id, event_code="RES_CONFIRMED", channel="EMAIL", language="km", subject="ការកក់បន្ទប់ត្រូវបានបញ្ជាក់: {{booking_ref}}", body_template="សួស្តី {{guest_name}} ការកក់បន្ទប់របស់អ្នក ({{arrival}} ដល់ {{departure}}) ត្រូវបានបញ្ជាក់។"),
        Notification(hotel_id=hotel.id, recipient_role_code="INVOFF", category="INVENTORY", severity="WARNING", title_en="Low Stock: Lemongrass Artisan Soap", title_km="ស្តុកទាប៖ សាប៊ូស្លឹកគ្រៃ", message_en="Stock (45 PCS) is below reorder level (80 PCS).", message_km="បរិមាណស្តុក (45) ទាបជាងកម្រិតបញ្ជាទិញ (80)។", link_path="/inventory"),
        Notification(hotel_id=hotel.id, recipient_role_code="FOM", category="OPERATIONS", severity="INFO", title_en="Room 108 OOO Block Active", title_km="បន្ទប់ 108 ត្រូវបានបិទជួសជុល", message_en="A/C compressor replacement scheduled for 3 nights.", link_path="/maintenance"),
    ])

    db.add_all([
        HotelSetting(hotel_id=hotel.id, setting_group="general", setting_key="operations", value_json={"inspection_mandatory": True, "allow_tentative_consume_inventory": False, "khr_cash_rounding": 100, "expense_attachment_threshold_usd": 100, "po_approval_threshold_usd": 500, "undo_window_minutes": 30}),
        DocumentTemplate(hotel_id=hotel.id, doc_type="INVOICE", language="en", name="Standard A4 Tax Invoice", body_html="<p>Thank you for staying with Angkor Heritage Boutique Hotel.</p>"),
        DocumentTemplate(hotel_id=hotel.id, doc_type="INVOICE", language="km", name="វិក្កយបត្រស្តង់ដារ A4", body_html="<p>សូមអរគុណសម្រាប់ការស្នាក់នៅសណ្ឋាគារ អង្គរ បេតិកភណ្ឌ។</p>"),
    ])

    db.add(
        AuditLog(
            hotel_id=hotel.id,
            actor_user_id=user_map["sysadmin"].id,
            actor_username="sysadmin",
            action="SYSTEM_SEED",
            entity_type="HOTEL",
            entity_id=str(hotel.id),
            changes_json={"hotel_code": hotel.code, "roles_seeded": len(ROLE_DEFINITIONS), "rooms_seeded": len(rooms_list)},
            reason="Initial SRS baseline seed",
        )
    )
    await db.commit()
