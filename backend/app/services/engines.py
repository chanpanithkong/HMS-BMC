"""Pure, deterministic, unit-tested business calculation engines (Section 15.2, NFR-MNT-006)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
from typing import Iterable


TWO_DP = Decimal("0.01")
ZERO_DP = Decimal("1")


def round_currency(amount: Decimal, currency: str = "USD") -> Decimal:
    if currency.upper() == "KHR":
        return amount.quantize(ZERO_DP, rounding=ROUND_HALF_UP)
    return amount.quantize(TWO_DP, rounding=ROUND_HALF_UP)


@dataclass(frozen=True)
class RateRule:
    rate_kind: str  # STANDARD, WEEKEND, SEASON, SPECIAL_DATE
    amount: Decimal
    valid_from: date | None = None
    valid_to: date | None = None
    weekdays: tuple[int, ...] | None = None  # Python weekday 0=Mon..6=Sun


@dataclass(frozen=True)
class NightlyPrice:
    night: date
    rate_kind: str
    base_rate: Decimal
    extra_person_amount: Decimal
    discount_amount: Decimal
    net_amount: Decimal


def resolve_nightly_rate(
    night: date,
    rules: Iterable[RateRule],
) -> tuple[str, Decimal]:
    """Precedence (BR-010): SPECIAL_DATE -> SEASON -> WEEKEND -> STANDARD."""
    rule_list = list(rules)
    for r in rule_list:
        if r.rate_kind == "SPECIAL_DATE" and r.valid_from and r.valid_to:
            if r.valid_from <= night < r.valid_to or (r.valid_from == night == r.valid_to):
                return ("SPECIAL_DATE", r.amount)

    for r in rule_list:
        if r.rate_kind == "SEASON" and r.valid_from and r.valid_to:
            if r.valid_from <= night < r.valid_to:
                return ("SEASON", r.amount)

    py_weekday = night.weekday()  # 0=Mon .. 6=Sun
    for r in rule_list:
        if r.rate_kind == "WEEKEND":
            days = r.weekdays if r.weekdays is not None else (4, 5)  # Fri, Sat default
            if py_weekday in days:
                return ("WEEKEND", r.amount)

    for r in rule_list:
        if r.rate_kind == "STANDARD":
            return ("STANDARD", r.amount)

    return ("STANDARD", Decimal("0.00"))


def calculate_stay_pricing(
    arrival: date,
    departure: date,
    rules: Iterable[RateRule],
    adults: int,
    children: int,
    base_occupancy: int,
    extra_adult_rate: Decimal = Decimal("0.00"),
    extra_child_rate: Decimal = Decimal("0.00"),
    discount_percent: Decimal = Decimal("0.00"),
    currency: str = "USD",
) -> list[NightlyPrice]:
    if departure <= arrival:
        raise ValueError("Departure must be after arrival (BR-002)")

    extra_adults = max(0, adults - base_occupancy)
    remaining_base = max(0, base_occupancy - adults)
    extra_children = max(0, children - remaining_base)
    extra_total = round_currency(
        Decimal(extra_adults) * extra_adult_rate + Decimal(extra_children) * extra_child_rate,
        currency,
    )

    nights: list[NightlyPrice] = []
    cur = arrival
    rule_list = list(rules)
    while cur < departure:
        kind, base = resolve_nightly_rate(cur, rule_list)
        gross = round_currency(base + extra_total, currency)
        disc = round_currency(gross * (discount_percent / Decimal("100")), currency)
        if disc > gross:
            disc = gross
        net = round_currency(gross - disc, currency)
        nights.append(
            NightlyPrice(
                night=cur,
                rate_kind=kind,
                base_rate=round_currency(base, currency),
                extra_person_amount=extra_total,
                discount_amount=disc,
                net_amount=net,
            )
        )
        cur += timedelta(days=1)
    return nights


@dataclass(frozen=True)
class TaxSpec:
    code: str
    name: str
    rate: Decimal  # e.g., Decimal("0.10") for 10%
    is_inclusive: bool
    applies_to: tuple[str, ...]
    calc_order: int
    compound_on: tuple[str, ...] = ()
    effective_from: date | None = None
    effective_to: date | None = None
    version: int = 1


@dataclass(frozen=True)
class TaxLineResult:
    tax_code: str
    tax_name: str
    rate: Decimal
    definition_version: int
    is_inclusive: bool
    base_amount: Decimal
    tax_amount: Decimal


def calculate_line_taxes(
    net_amount: Decimal,
    category: str,
    business_date: date,
    tax_specs: Iterable[TaxSpec],
    currency: str = "USD",
) -> list[TaxLineResult]:
    """Calculate taxes & service charges per line (BR-013, Section 6.6)."""
    applicable = [
        t
        for t in tax_specs
        if (not t.applies_to or category in t.applies_to or "*" in t.applies_to)
        and (t.effective_from is None or t.effective_from <= business_date)
        and (t.effective_to is None or business_date <= t.effective_to)
    ]
    applicable.sort(key=lambda t: t.calc_order)

    results: list[TaxLineResult] = []
    calculated_by_code: dict[str, Decimal] = {}

    for spec in applicable:
        if spec.is_inclusive:
            tax_amt = round_currency(
                net_amount - (net_amount / (Decimal("1") + spec.rate)),
                currency,
            )
            base_amt = round_currency(net_amount - tax_amt, currency)
        else:
            base_amt = net_amount
            for prev_code in spec.compound_on:
                base_amt += calculated_by_code.get(prev_code, Decimal("0.00"))
            base_amt = round_currency(base_amt, currency)
            tax_amt = round_currency(base_amt * spec.rate, currency)

        calculated_by_code[spec.code] = tax_amt
        results.append(
            TaxLineResult(
                tax_code=spec.code,
                tax_name=spec.name,
                rate=spec.rate,
                definition_version=spec.version,
                is_inclusive=spec.is_inclusive,
                base_amount=base_amt,
                tax_amount=tax_amt,
            )
        )
    return results


@dataclass(frozen=True)
class CurrencyConversionResult:
    tendered_currency: str
    tendered_amount: Decimal
    exchange_rate: Decimal
    base_amount: Decimal
    rounding_diff_base: Decimal
    cash_rounded_tendered: Decimal


def convert_to_base_currency(
    tendered_amount: Decimal,
    tendered_currency: str,
    base_currency: str,
    rate_base_to_tendered: Decimal,
    khr_cash_rounding_unit: int = 100,
    is_cash: bool = False,
) -> CurrencyConversionResult:
    """
    Convert payment to base currency (BR-021, AT-BILL-02).
    For USD base -> KHR at rate 4100:
    23.03 USD * 4100 = 94,423 KHR -> cash rounded to 100 = 94,400 KHR.
    Base equivalent of 94,400 KHR at 4100 = 23.02 USD; rounding_diff = 0.01 USD if settling 23.03.
    """
    t_cur = tendered_currency.upper()
    b_cur = base_currency.upper()
    if t_cur == b_cur:
        amt = round_currency(tendered_amount, b_cur)
        return CurrencyConversionResult(
            tendered_currency=t_cur,
            tendered_amount=amt,
            exchange_rate=Decimal("1.000000"),
            base_amount=amt,
            rounding_diff_base=Decimal("0.00"),
            cash_rounded_tendered=amt,
        )

    if rate_base_to_tendered <= 0:
        raise ValueError("Exchange rate must be positive")

    t_amt = round_currency(tendered_amount, t_cur)
    if is_cash and t_cur == "KHR" and khr_cash_rounding_unit > 1:
        unit = Decimal(khr_cash_rounding_unit)
        rounded_khr = (t_amt / unit).quantize(Decimal("1"), rounding=ROUND_HALF_UP) * unit
        base_amt = round_currency(rounded_khr / rate_base_to_tendered, b_cur)
        exact_base = round_currency(t_amt / rate_base_to_tendered, b_cur)
        diff = round_currency(exact_base - base_amt, b_cur)
        return CurrencyConversionResult(
            tendered_currency=t_cur,
            tendered_amount=rounded_khr,
            exchange_rate=rate_base_to_tendered,
            base_amount=base_amt,
            rounding_diff_base=diff,
            cash_rounded_tendered=rounded_khr,
        )

    base_amt = round_currency(t_amt / rate_base_to_tendered, b_cur)
    return CurrencyConversionResult(
        tendered_currency=t_cur,
        tendered_amount=t_amt,
        exchange_rate=rate_base_to_tendered,
        base_amount=base_amt,
        rounding_diff_base=Decimal("0.00"),
        cash_rounded_tendered=t_amt,
    )


def compute_folio_balance(
    posted_net_charges: Decimal,
    posted_taxes: Decimal,
    allocated_payments: Decimal,
    completed_refunds: Decimal,
    approved_adjustments: Decimal = Decimal("0.00"),
) -> Decimal:
    """Derived balance formula (BR-015). Never editable."""
    return round_currency(
        posted_net_charges + posted_taxes - allocated_payments + completed_refunds + approved_adjustments,
        "USD",
    )


def compute_weighted_average_cost(
    current_qty: Decimal,
    current_avg_cost: Decimal,
    received_qty: Decimal,
    received_unit_cost: Decimal,
) -> Decimal:
    """Weighted average cost on receipt (BR-035, AT-INV-03)."""
    if received_qty <= 0:
        return current_avg_cost
    total_qty = current_qty + received_qty
    if total_qty <= 0:
        return received_unit_cost
    total_val = (current_qty * current_avg_cost) + (received_qty * received_unit_cost)
    return (total_val / total_qty).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
