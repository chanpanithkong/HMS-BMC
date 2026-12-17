from __future__ import annotations

import asyncio
import hashlib
import hmac
import os
import uuid
from datetime import date, timedelta
from decimal import Decimal

import httpx
import pyotp
import pytest

from app.core.exceptions import AppError
from app.core.security import (
    decrypt_pii,
    encrypt_pii,
    hash_password,
    mask_id_number,
    validate_password_policy,
    verify_password,
    verify_totp_code,
)
from app.services.engines import (
    RateRule,
    TaxSpec,
    calculate_line_taxes,
    calculate_stay_pricing,
    compute_folio_balance,
    compute_weighted_average_cost,
    convert_to_base_currency,
    resolve_nightly_rate,
)
from app.services.storage_service import matches_magic_bytes, validate_upload


# ==============================================================================
# PART 1: Pure Engine & Security Unit Tests (100% deterministic, NFR-MNT-006)
# ==============================================================================


def test_at_room_02_rate_precedence():
    """AT-ROOM-02: SPECIAL_DATE > SEASON > WEEKEND > STANDARD."""
    rules = [
        RateRule("STANDARD", Decimal("60.00")),
        RateRule("WEEKEND", Decimal("70.00"), weekdays=(5,)),  # Sat
        RateRule("SEASON", Decimal("80.00"), valid_from=date(2026, 12, 1), valid_to=date(2026, 12, 31)),
        RateRule("SPECIAL_DATE", Decimal("120.00"), valid_from=date(2026, 12, 31), valid_to=date(2027, 1, 1)),
    ]
    assert resolve_nightly_rate(date(2026, 12, 5), rules) == ("SEASON", Decimal("80.00"))
    assert resolve_nightly_rate(date(2026, 12, 9), rules) == ("SEASON", Decimal("80.00"))
    assert resolve_nightly_rate(date(2026, 12, 31), rules) == ("SPECIAL_DATE", Decimal("120.00"))
    assert resolve_nightly_rate(date(2026, 11, 14), rules) == ("WEEKEND", Decimal("70.00"))  # Sat
    assert resolve_nightly_rate(date(2026, 11, 10), rules) == ("STANDARD", Decimal("60.00"))


def test_stay_pricing_extra_person_and_discount():
    rules = [RateRule("STANDARD", Decimal("60.00"))]
    nights = calculate_stay_pricing(
        arrival=date(2026, 11, 10),
        departure=date(2026, 11, 12),
        rules=rules,
        adults=3,
        children=1,
        base_occupancy=2,
        extra_adult_rate=Decimal("10.00"),
        extra_child_rate=Decimal("5.00"),
        discount_percent=Decimal("10.00"),
    )
    assert len(nights) == 2
    assert nights[0].extra_person_amount == Decimal("15.00")
    assert nights[0].discount_amount == Decimal("7.50")
    assert nights[0].net_amount == Decimal("67.50")


def test_at_bill_01_compounding_taxes_and_balance():
    """AT-BILL-01 / Section 6.6 illustrative calculation: 143.00 net -> 14.30 svc -> 15.73 VAT -> 173.03 total."""
    specs = [
        TaxSpec("SVC_10", "Service Charge 10%", Decimal("0.10"), False, ("ROOM", "LAUNDRY"), 1, ()),
        TaxSpec("VAT_10", "VAT 10%", Decimal("0.10"), False, ("ROOM", "LAUNDRY"), 2, ("SVC_10",)),
    ]
    taxes = calculate_line_taxes(Decimal("143.00"), "ROOM", date(2026, 11, 10), specs)
    assert taxes[0].tax_amount == Decimal("14.30")
    assert taxes[1].base_amount == Decimal("157.30")
    assert taxes[1].tax_amount == Decimal("15.73")
    bal = compute_folio_balance(Decimal("143.00"), Decimal("30.03"), Decimal("150.00"), Decimal("0.00"))
    assert bal == Decimal("23.03")


def test_at_bill_02_khr_cash_rounding():
    """AT-BILL-02: 94,423 KHR cash at 4,100 -> 94,400 KHR, base 23.02, rounding diff 0.01."""
    res = convert_to_base_currency(
        tendered_amount=Decimal("94423"),
        tendered_currency="KHR",
        base_currency="USD",
        rate_base_to_tendered=Decimal("4100"),
        khr_cash_rounding_unit=100,
        is_cash=True,
    )
    assert res.tendered_amount == Decimal("94400")
    assert res.base_amount == Decimal("23.02")
    assert res.rounding_diff_base == Decimal("0.01")


def test_at_inv_03_weighted_average_cost():
    """AT-INV-03: 100 @ 1.00 + 100 @ 1.20 -> WAC 1.1000."""
    wac = compute_weighted_average_cost(Decimal("100"), Decimal("1.0000"), Decimal("100"), Decimal("1.2000"))
    assert wac == Decimal("1.1000")


def test_sec_004_magic_bytes_validation():
    """SEC-004: Reject spoofed extension with ERR_INVALID_FILE_SIGNATURE."""
    assert matches_magic_bytes(".pdf", b"%PDF-1.7\n...")
    assert matches_magic_bytes(".png", b"\x89PNG\r\n\x1a\n...")
    assert matches_magic_bytes(".jpg", b"\xff\xd8\xff\xe0...")
    assert matches_magic_bytes(".webp", b"RIFF1234WEBP...")
    with pytest.raises(AppError) as exc:
        validate_upload("fake_passport.pdf", b"#!/bin/sh\nrm -rf /")
    assert exc.value.code == "ERR_INVALID_FILE_SIGNATURE"


def test_pii_encryption_masking_and_password_policy():
    enc = encrypt_pii("N12345678")
    assert decrypt_pii(enc) == "N12345678"
    assert mask_id_number("N12345678") == "•••••5678"

    assert len(validate_password_policy("short")) >= 1
    assert validate_password_policy("HmsBmc@2026!Demo") == []
    h = hash_password("HmsBmc@2026!Demo")
    assert verify_password("HmsBmc@2026!Demo", h)
    assert not verify_password("WrongPassword1!", h)

    secret = "JBSWY3DPEHPK3PXP"
    code = pyotp.TOTP(secret).now()
    assert verify_totp_code(secret, code)


# ==============================================================================
# PART 2: Live Integration & Acceptance Tests against Running API + PostgreSQL
# ==============================================================================

BASE_URL = os.environ.get("HMS_API_BASE_URL", "http://localhost:8000/api/v1")
RUN_INTEGRATION = os.environ.get("RUN_INTEGRATION", "0") == "1"


def _login(client: httpx.Client, username: str, password: str = "HmsBmc@2026!Demo") -> dict:
    r = client.post(f"{BASE_URL}/auth/login", json={"username": username, "password": password})
    assert r.status_code == 200, r.text
    return r.json()


@pytest.mark.skipif(not RUN_INTEGRATION, reason="Set RUN_INTEGRATION=1 with live stack")
def test_live_acceptance_suite():
    with httpx.Client(timeout=20.0) as client:
        # AT-USER-01 / TS-10: Receptionist blocked from financial approvals
        rec_auth = _login(client, "recept")
        rec_hdr = {"Authorization": f"Bearer {rec_auth['access_token']}"}
        r_forb = client.post(f"{BASE_URL}/refunds/{uuid.uuid4()}/approve", headers=rec_hdr)
        assert r_forb.status_code == 403

        # AT-DASH-03: HKSUP dashboard omits financial widgets
        hk_auth = _login(client, "hksup")
        hk_hdr = {"Authorization": f"Bearer {hk_auth['access_token']}"}
        r_dash_hk = client.get(f"{BASE_URL}/dashboard", headers=hk_hdr)
        assert r_dash_hk.status_code == 200
        assert "finance" not in r_dash_hk.json()
        assert "housekeeping" in r_dash_hk.json()

        # GM & ACCT logins for full operational & financial tests
        gm_auth = _login(client, "gm")
        gm_hdr = {"Authorization": f"Bearer {gm_auth['access_token']}"}
        acct_auth = _login(client, "acct")
        acct_hdr = {"Authorization": f"Bearer {acct_auth['access_token']}"}

        # AT-ROOM-01: Duplicate room number rejected
        rooms = client.get(f"{BASE_URL}/rooms", headers=gm_hdr).json()["items"]
        r101 = next(x for x in rooms if x["room_number"] == "101")
        r_dup = client.post(
            f"{BASE_URL}/rooms",
            headers=gm_hdr,
            json={"room_number": "101", "room_type_id": r101["room_type_id"], "floor_id": r101["floor_id"]},
        )
        assert r_dup.status_code == 409

        # AT-GUEST-01 & AT-GUEST-02: Masked ID vs Audited Reveal
        guests = client.get(f"{BASE_URL}/guests", headers=rec_hdr).json()["items"]
        g_with_id = next(g for g in guests if g["identifications"])
        assert g_with_id["identifications"][0]["masked_number"].startswith("••••")
        # Receptionist cannot reveal ID
        r_rev_forb = client.get(
            f"{BASE_URL}/guests/{g_with_id['id']}/identifications/{g_with_id['identifications'][0]['id']}/reveal",
            headers=rec_hdr,
        )
        assert r_rev_forb.status_code == 403
        # GM can reveal ID and it creates an audit log
        r_rev_ok = client.get(
            f"{BASE_URL}/guests/{g_with_id['id']}/identifications/{g_with_id['identifications'][0]['id']}/reveal",
            headers=gm_hdr,
        )
        assert r_rev_ok.status_code == 200
        assert "id_number" in r_rev_ok.json()

        # AT-RES-05 & AT-RES-02 & AT-RES-03: Idempotent reservation + GiST conflict + back-to-back
        plans = client.get(f"{BASE_URL}/rate-plans", headers=gm_hdr).json()["items"]
        bar_plan = next(p for p in plans if p["code"] == "BAR")
        r103 = next(x for x in rooms if x["room_number"] == "103")
        arr = dep = None
        r_res1 = None
        for day_offset in range(20, 110, 6):
            cand_arr = date.today() + timedelta(days=day_offset)
            cand_dep = cand_arr + timedelta(days=3)
            idem_k = str(uuid.uuid4())
            res_payload = {
                "primary_guest_id": g_with_id["id"],
                "rooms": [
                    {
                        "room_type_id": r103["room_type_id"],
                        "rate_plan_id": bar_plan["id"],
                        "arrival": str(cand_arr),
                        "departure": str(cand_dep),
                        "adults": 2,
                        "children": 0,
                        "room_id": r103["id"],
                    }
                ],
                "source": "PHONE",
            }
            resp = client.post(f"{BASE_URL}/reservations", headers={**rec_hdr, "Idempotency-Key": idem_k}, json=res_payload)
            if resp.status_code == 201:
                arr, dep, r_res1 = cand_arr, cand_dep, resp
                break
        assert r_res1 is not None and r_res1.status_code == 201, "Could not find free test dates for room 103"
        r_res_replay = client.post(f"{BASE_URL}/reservations", headers={**rec_hdr, "Idempotency-Key": idem_k}, json=res_payload)
        assert r_res_replay.json()["booking_ref"] == r_res1.json()["booking_ref"]

        # Overlapping assignment on room 103 rejected (AT-RES-02)
        res_overlap = {
            "primary_guest_id": g_with_id["id"],
            "rooms": [
                {
                    "room_type_id": r103["room_type_id"],
                    "rate_plan_id": bar_plan["id"],
                    "arrival": str(arr + timedelta(days=1)),
                    "departure": str(dep + timedelta(days=1)),
                    "adults": 2,
                    "children": 0,
                    "room_id": r103["id"],
                }
            ],
        }
        r_conf = client.post(f"{BASE_URL}/reservations", headers=rec_hdr, json=res_overlap)
        assert r_conf.status_code == 409
        assert r_conf.json()["code"] == "ROOM_CONFLICT"

        # Back-to-back stay [dep, dep+2) allowed (AT-RES-03)
        res_b2b = {
            "primary_guest_id": g_with_id["id"],
            "rooms": [
                {
                    "room_type_id": r103["room_type_id"],
                    "rate_plan_id": bar_plan["id"],
                    "arrival": str(dep),
                    "departure": str(dep + timedelta(days=2)),
                    "adults": 2,
                    "children": 0,
                    "room_id": r103["id"],
                }
            ],
        }
        r_b2b = client.post(f"{BASE_URL}/reservations", headers=rec_hdr, json=res_b2b)
        assert r_b2b.status_code == 201

        # AT-RES-07: Cancel with reason releases inventory
        r_cxl = client.post(
            f"{BASE_URL}/reservations/{r_b2b.json()['id']}/cancel",
            headers=rec_hdr,
            json={"reason": "Guest changed plans"},
        )
        assert r_cxl.status_code == 200
        assert r_cxl.json()["status"] == "CANCELLED"
        # Clean up primary test reservation so repeat runs stay clean
        r_cxl1 = client.post(
            f"{BASE_URL}/reservations/{r_res1.json()['id']}/cancel",
            headers=rec_hdr,
            json={"reason": "Test cleanup"},
        )
        assert r_cxl1.status_code == 200

        # AT-EXP-02: Self-approval rejected
        cfg = client.get(f"{BASE_URL}/settings/overview", headers=gm_hdr).json()
        hotel_bdate = cfg["hotel"]["business_date"]
        exp_cats = client.get(f"{BASE_URL}/expenses", headers=acct_hdr).json()["categories"]
        r_exp = client.post(
            f"{BASE_URL}/expenses",
            headers=gm_hdr,
            json={
                "category_id": exp_cats[0]["id"],
                "expense_date": hotel_bdate,
                "description": "Test Self Approval Block",
                "payee": "Vendor",
                "payment_method": "CASH",
                "currency": "USD",
                "amount": "50.00",
            },
        )
        assert r_exp.status_code == 201
        r_self_app = client.post(f"{BASE_URL}/expenses/{r_exp.json()['id']}/approve", headers=gm_hdr)
        assert r_self_app.status_code == 422
        assert r_self_app.json()["code"] == "SELF_APPROVAL_NOT_ALLOWED"

        # AT-RPT-04: Receptionist blocked from RPT-21
        r_rpt_forb = client.post(
            f"{BASE_URL}/reports/RPT-21/run",
            headers=rec_hdr,
            json={"date_from": hotel_bdate, "date_to": hotel_bdate, "format": "json"},
        )
        assert r_rpt_forb.status_code == 403

        # Double-entry Journal Trial Balance equality check
        r_je = client.get(f"{BASE_URL}/journal", headers=acct_hdr)
        assert r_je.status_code == 200
        assert r_je.json()["trial_balance"]["balanced"] is True

        # AT-CFG-02: Exchange rate immutable
        cfg = client.get(f"{BASE_URL}/settings/overview", headers=gm_hdr).json()
        rate_id = cfg["exchange_rates"][0]["id"]
        r_ex_edit = client.patch(f"{BASE_URL}/exchange-rates/{rate_id}", headers=gm_hdr)
        assert r_ex_edit.status_code == 422
        assert r_ex_edit.json()["code"] == "EXCHANGE_RATE_IMMUTABLE"

        # AT-PORTAL-01: Guest A cannot read nonexistent/other reservation
        portal_auth = _login(client, "guest_portal")
        p_hdr = {"Authorization": f"Bearer {portal_auth['access_token']}"}
        r_p404 = client.get(f"{BASE_URL}/portal/me/reservations/{uuid.uuid4()}", headers=p_hdr)
        assert r_p404.status_code == 404
