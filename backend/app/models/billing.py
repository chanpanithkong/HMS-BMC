from __future__ import annotations

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import AuditTimestampMixin, UUIDPrimaryKeyMixin, utcnow


class ExchangeRate(Base, UUIDPrimaryKeyMixin, AuditTimestampMixin):
    """Immutable once used (BR-044, AT-CFG-02)."""

    __tablename__ = "exchange_rates"

    hotel_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("hotels.id", ondelete="RESTRICT"), nullable=False
    )
    from_currency: Mapped[str] = mapped_column(String(3), nullable=False)
    to_currency: Mapped[str] = mapped_column(String(3), nullable=False)
    rate: Mapped[Decimal] = mapped_column(Numeric(14, 6), nullable=False)
    effective_from: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
    source: Mapped[str] = mapped_column(String(80), default="MANUAL", nullable=False)
    is_used: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    __table_args__ = (
        UniqueConstraint(
            "hotel_id", "from_currency", "to_currency", "effective_from",
            name="uq_exchange_rate_effective",
        ),
        CheckConstraint("rate > 0", name="ck_exchange_rate_pos"),
    )


class TaxDefinition(Base, UUIDPrimaryKeyMixin, AuditTimestampMixin):
    """Configurable tax and service-charge definitions (BR-013, AT-CFG-01)."""

    __tablename__ = "tax_definitions"

    hotel_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("hotels.id", ondelete="RESTRICT"), nullable=False
    )
    code: Mapped[str] = mapped_column(String(30), nullable=False)
    name_en: Mapped[str] = mapped_column(String(120), nullable=False)
    name_km: Mapped[str | None] = mapped_column(String(120), nullable=True)
    rate: Mapped[Decimal] = mapped_column(Numeric(8, 4), nullable=False)
    is_inclusive: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    applies_to: Mapped[list[str]] = mapped_column(JSONB, default=list, nullable=False)
    calc_order: Mapped[int] = mapped_column(SmallInteger, default=1, nullable=False)
    compound_on: Mapped[list[str]] = mapped_column(JSONB, default=list, nullable=False)
    effective_from: Mapped[date] = mapped_column(Date, nullable=False)
    effective_to: Mapped[date | None] = mapped_column(Date, nullable=True)
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    __table_args__ = (
        CheckConstraint("rate >= 0", name="ck_tax_rate_nonneg"),
    )


class PaymentMethod(Base, UUIDPrimaryKeyMixin, AuditTimestampMixin):
    __tablename__ = "payment_methods"

    hotel_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("hotels.id", ondelete="RESTRICT"), nullable=False
    )
    code: Mapped[str] = mapped_column(String(30), nullable=False)
    name_en: Mapped[str] = mapped_column(String(100), nullable=False)
    name_km: Mapped[str | None] = mapped_column(String(100), nullable=True)
    requires_reference: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_cash: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_card_terminal: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    __table_args__ = (UniqueConstraint("hotel_id", "code", name="uq_payment_method_code"),)


class NumberingSeries(Base, UUIDPrimaryKeyMixin, AuditTimestampMixin):
    """Row-locked document numbering series (BR-017)."""

    __tablename__ = "numbering_series"

    hotel_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("hotels.id", ondelete="RESTRICT"), nullable=False
    )
    doc_type: Mapped[str] = mapped_column(String(20), nullable=False)
    year: Mapped[int] = mapped_column(Integer, nullable=False)
    prefix: Mapped[str] = mapped_column(String(20), nullable=False)
    next_number: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    padding: Mapped[int] = mapped_column(SmallInteger, default=6, nullable=False)

    __table_args__ = (
        UniqueConstraint("hotel_id", "doc_type", "year", name="uq_numbering_series"),
    )


class CashierShift(Base, UUIDPrimaryKeyMixin, AuditTimestampMixin):
    """Per-cashier open/close shift with multi-currency float and blind count (BR-041)."""

    __tablename__ = "cashier_shifts"

    hotel_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("hotels.id", ondelete="RESTRICT"), nullable=False
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    business_date: Mapped[date] = mapped_column(Date, nullable=False)
    opened_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    opening_float: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    expected_cash: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    counted_cash: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    variance: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="OPEN", nullable=False)
    approved_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    __table_args__ = (
        CheckConstraint(
            "status IN ('OPEN', 'CLOSED', 'PENDING_APPROVAL', 'APPROVED')",
            name="ck_shift_status",
        ),
    )


class NightAudit(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "night_audits"

    hotel_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("hotels.id", ondelete="RESTRICT"), nullable=False
    )
    business_date: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="COMPLETED", nullable=False)
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    run_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    rooms_posted: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    no_shows_processed: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    tentative_expired: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    open_shifts_flagged: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    unbalanced_folios_flagged: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    summary_json: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)

    __table_args__ = (
        UniqueConstraint("hotel_id", "business_date", name="uq_night_audit_date"),
    )


class ArAccount(Base, UUIDPrimaryKeyMixin, AuditTimestampMixin):
    __tablename__ = "ar_accounts"

    hotel_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("hotels.id", ondelete="RESTRICT"), nullable=False
    )
    company_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("companies.id", ondelete="RESTRICT"), nullable=False
    )
    account_number: Mapped[str] = mapped_column(String(30), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="ACTIVE", nullable=False)

    __table_args__ = (UniqueConstraint("hotel_id", "account_number", name="uq_ar_account_num"),)


class Folio(Base, UUIDPrimaryKeyMixin, AuditTimestampMixin):
    __tablename__ = "folios"

    hotel_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("hotels.id", ondelete="RESTRICT"), nullable=False
    )
    folio_number: Mapped[str] = mapped_column(String(30), nullable=False)
    folio_type: Mapped[str] = mapped_column(String(20), default="GUEST", nullable=False)
    reservation_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("reservations.id", ondelete="RESTRICT"), nullable=True
    )
    reservation_room_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("reservation_rooms.id", ondelete="RESTRICT"), nullable=True
    )
    guest_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("guests.id", ondelete="RESTRICT"), nullable=True
    )
    company_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("companies.id", ondelete="RESTRICT"), nullable=True
    )
    ar_account_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("ar_accounts.id", ondelete="RESTRICT"), nullable=True
    )
    currency: Mapped[str] = mapped_column(String(3), default="USD", nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="OPEN", nullable=False)
    routing_rules: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)

    charges: Mapped[list[FolioCharge]] = relationship(
        back_populates="folio", lazy="selectin"
    )

    __table_args__ = (
        UniqueConstraint("hotel_id", "folio_number", name="uq_folio_number"),
        CheckConstraint(
            "folio_type IN ('GUEST', 'MASTER', 'COMPANY', 'NON_RESIDENT')",
            name="ck_folio_type",
        ),
        CheckConstraint("status IN ('OPEN', 'CLOSED', 'TRANSFERRED_AR')", name="ck_folio_status"),
    )


class FolioCharge(Base, UUIDPrimaryKeyMixin, AuditTimestampMixin):
    """Insert-only folio charges (BR-015, BR-024)."""

    __tablename__ = "folio_charges"

    hotel_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("hotels.id", ondelete="RESTRICT"), nullable=False
    )
    folio_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("folios.id", ondelete="RESTRICT"), nullable=False
    )
    charge_code: Mapped[str] = mapped_column(String(30), nullable=False)
    category: Mapped[str] = mapped_column(String(30), nullable=False)
    description: Mapped[str] = mapped_column(String(255), nullable=False)
    business_date: Mapped[date] = mapped_column(Date, nullable=False)
    quantity: Mapped[Decimal] = mapped_column(Numeric(12, 3), default=Decimal("1"), nullable=False)
    unit_price: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    discount_amount: Mapped[Decimal] = mapped_column(
        Numeric(14, 2), default=Decimal("0.00"), nullable=False
    )
    net_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    tax_amount: Mapped[Decimal] = mapped_column(
        Numeric(14, 2), default=Decimal("0.00"), nullable=False
    )
    gross_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="POSTED", nullable=False)
    void_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    voided_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    voided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    reverses_charge_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("folio_charges.id", ondelete="RESTRICT"), nullable=True
    )
    invoice_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("invoices.id", ondelete="RESTRICT"), nullable=True
    )
    source_type: Mapped[str | None] = mapped_column(String(30), nullable=True)
    source_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)

    folio: Mapped[Folio] = relationship(back_populates="charges")
    taxes: Mapped[list[ChargeTax]] = relationship(
        back_populates="charge", cascade="all, delete-orphan", lazy="selectin"
    )

    __table_args__ = (
        CheckConstraint("status IN ('POSTED', 'VOIDED')", name="ck_charge_status"),
        Index("ix_folio_charges_folio_status", "folio_id", "status"),
        Index("ix_folio_charges_bdate_cat", "hotel_id", "business_date", "category"),
    )


class ChargeTax(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "charge_taxes"

    charge_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("folio_charges.id", ondelete="CASCADE"), nullable=False
    )
    tax_definition_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("tax_definitions.id", ondelete="RESTRICT"), nullable=False
    )
    tax_code: Mapped[str] = mapped_column(String(30), nullable=False)
    tax_name: Mapped[str] = mapped_column(String(120), nullable=False)
    rate: Mapped[Decimal] = mapped_column(Numeric(8, 4), nullable=False)
    definition_version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    is_inclusive: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    base_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    tax_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)

    charge: Mapped[FolioCharge] = relationship(back_populates="taxes")


class Invoice(Base, UUIDPrimaryKeyMixin, AuditTimestampMixin):
    __tablename__ = "invoices"

    hotel_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("hotels.id", ondelete="RESTRICT"), nullable=False
    )
    series: Mapped[str] = mapped_column(String(20), default="INV", nullable=False)
    invoice_number: Mapped[str] = mapped_column(String(40), nullable=False)
    invoice_type: Mapped[str] = mapped_column(String(20), default="INVOICE", nullable=False)
    original_invoice_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("invoices.id", ondelete="RESTRICT"), nullable=True
    )
    folio_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("folios.id", ondelete="RESTRICT"), nullable=False
    )
    bill_to: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    currency: Mapped[str] = mapped_column(String(3), default="USD", nullable=False)
    net_total: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    tax_total: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    grand_total: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    business_date: Mapped[date] = mapped_column(Date, nullable=False)
    issued_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
    status: Mapped[str] = mapped_column(String(20), default="ISSUED", nullable=False)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    lines: Mapped[list[InvoiceLine]] = relationship(
        back_populates="invoice", cascade="all, delete-orphan", lazy="selectin"
    )

    __table_args__ = (
        UniqueConstraint("hotel_id", "series", "invoice_number", name="uq_invoice_number"),
        CheckConstraint("invoice_type IN ('INVOICE', 'CREDIT_NOTE')", name="ck_invoice_type"),
        CheckConstraint("status IN ('ISSUED', 'VOID')", name="ck_invoice_status"),
        CheckConstraint("grand_total = net_total + tax_total", name="ck_invoice_totals"),
    )


class InvoiceLine(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "invoice_lines"

    invoice_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("invoices.id", ondelete="CASCADE"), nullable=False
    )
    charge_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("folio_charges.id", ondelete="RESTRICT"), nullable=True
    )
    description: Mapped[str] = mapped_column(String(255), nullable=False)
    category: Mapped[str] = mapped_column(String(30), nullable=False)
    quantity: Mapped[Decimal] = mapped_column(Numeric(12, 3), nullable=False)
    unit_price: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    discount_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    net_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    tax_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    gross_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)

    invoice: Mapped[Invoice] = relationship(back_populates="lines")


class Payment(Base, UUIDPrimaryKeyMixin, AuditTimestampMixin):
    """Mixed-currency payments without card PAN/CVV storage (A-12, BR-021)."""

    __tablename__ = "payments"

    hotel_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("hotels.id", ondelete="RESTRICT"), nullable=False
    )
    receipt_number: Mapped[str] = mapped_column(String(40), nullable=False)
    method: Mapped[str] = mapped_column(String(30), nullable=False)
    tendered_currency: Mapped[str] = mapped_column(String(3), nullable=False)
    tendered_amount: Mapped[Decimal] = mapped_column(Numeric(16, 2), nullable=False)
    exchange_rate_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("exchange_rates.id", ondelete="RESTRICT"), nullable=True
    )
    exchange_rate_value: Mapped[Decimal] = mapped_column(
        Numeric(14, 6), default=Decimal("1.000000"), nullable=False
    )
    base_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    rounding_diff_base: Mapped[Decimal] = mapped_column(
        Numeric(14, 2), default=Decimal("0.00"), nullable=False
    )
    reference: Mapped[str | None] = mapped_column(String(120), nullable=True)
    card_last4: Mapped[str | None] = mapped_column(String(4), nullable=True)
    approval_code: Mapped[str | None] = mapped_column(String(40), nullable=True)
    reservation_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("reservations.id", ondelete="RESTRICT"), nullable=True
    )
    folio_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("folios.id", ondelete="RESTRICT"), nullable=True
    )
    shift_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("cashier_shifts.id", ondelete="RESTRICT"), nullable=True
    )
    business_date: Mapped[date] = mapped_column(Date, nullable=False)
    paid_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
    status: Mapped[str] = mapped_column(String(20), default="POSTED", nullable=False)
    is_deposit: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    reversed_by_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    reversal_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    idempotency_key: Mapped[str | None] = mapped_column(String(128), unique=True, nullable=True)

    __table_args__ = (
        UniqueConstraint("hotel_id", "receipt_number", name="uq_payment_receipt_num"),
        CheckConstraint("tendered_amount > 0 AND base_amount > 0", name="ck_payment_pos"),
        CheckConstraint("status IN ('POSTED', 'PENDING', 'REVERSED')", name="ck_payment_status"),
        Index("ix_payments_bdate_method", "hotel_id", "business_date", "method"),
    )


class PaymentAllocation(Base, UUIDPrimaryKeyMixin, AuditTimestampMixin):
    __tablename__ = "payment_allocations"

    payment_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("payments.id", ondelete="RESTRICT"), nullable=False
    )
    folio_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("folios.id", ondelete="RESTRICT"), nullable=False
    )
    invoice_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("invoices.id", ondelete="RESTRICT"), nullable=True
    )
    amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)

    __table_args__ = (
        CheckConstraint("amount > 0", name="ck_alloc_pos"),
        Index("ix_alloc_folio", "folio_id"),
    )


class Refund(Base, UUIDPrimaryKeyMixin, AuditTimestampMixin):
    __tablename__ = "refunds"

    hotel_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("hotels.id", ondelete="RESTRICT"), nullable=False
    )
    refund_number: Mapped[str] = mapped_column(String(40), nullable=False)
    folio_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("folios.id", ondelete="RESTRICT"), nullable=True
    )
    reservation_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("reservations.id", ondelete="RESTRICT"), nullable=True
    )
    payment_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("payments.id", ondelete="RESTRICT"), nullable=True
    )
    method: Mapped[str] = mapped_column(String(30), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), default="USD", nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    reference: Mapped[str | None] = mapped_column(String(120), nullable=True)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    requested_by: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    approved_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=True
    )
    shift_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("cashier_shifts.id", ondelete="RESTRICT"), nullable=True
    )
    business_date: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="PENDING", nullable=False)
    idempotency_key: Mapped[str | None] = mapped_column(String(128), unique=True, nullable=True)

    __table_args__ = (
        UniqueConstraint("hotel_id", "refund_number", name="uq_refund_num"),
        CheckConstraint("amount > 0", name="ck_refund_pos"),
        CheckConstraint(
            "status IN ('PENDING', 'APPROVED', 'COMPLETED', 'REJECTED')",
            name="ck_refund_status",
        ),
        CheckConstraint("approved_by IS NULL OR approved_by <> requested_by", name="ck_refund_sod"),
    )


class Adjustment(Base, UUIDPrimaryKeyMixin, AuditTimestampMixin):
    __tablename__ = "adjustments"

    hotel_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("hotels.id", ondelete="RESTRICT"), nullable=False
    )
    folio_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("folios.id", ondelete="RESTRICT"), nullable=False
    )
    adjustment_type: Mapped[str] = mapped_column(String(30), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    requested_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    approved_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    business_date: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="APPROVED", nullable=False)


class JournalEntry(Base, UUIDPrimaryKeyMixin, AuditTimestampMixin):
    """Double-entry accounting journal for Reports Trial Balance verification."""

    __tablename__ = "journal_entries"

    hotel_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("hotels.id", ondelete="RESTRICT"), nullable=False
    )
    entry_number: Mapped[str] = mapped_column(String(40), nullable=False)
    business_date: Mapped[date] = mapped_column(Date, nullable=False)
    source_type: Mapped[str] = mapped_column(String(40), nullable=False)
    source_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    description: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="POSTED", nullable=False)

    lines: Mapped[list[JournalLine]] = relationship(
        back_populates="entry", cascade="all, delete-orphan", lazy="selectin"
    )

    __table_args__ = (UniqueConstraint("hotel_id", "entry_number", name="uq_journal_entry_num"),)


class JournalLine(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "journal_lines"

    entry_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("journal_entries.id", ondelete="CASCADE"), nullable=False
    )
    account_code: Mapped[str] = mapped_column(String(20), nullable=False)
    account_name: Mapped[str] = mapped_column(String(120), nullable=False)
    debit: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0.00"), nullable=False)
    credit: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0.00"), nullable=False)
    memo: Mapped[str | None] = mapped_column(String(200), nullable=True)

    entry: Mapped[JournalEntry] = relationship(back_populates="lines")

    __table_args__ = (
        CheckConstraint("debit >= 0 AND credit >= 0", name="ck_jl_nonneg"),
    )
