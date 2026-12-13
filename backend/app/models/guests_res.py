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
    LargeBinary,
    Numeric,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import DATERANGE, ExcludeConstraint, JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import AuditTimestampMixin, UUIDPrimaryKeyMixin, utcnow


class Company(Base, UUIDPrimaryKeyMixin, AuditTimestampMixin):
    """Corporate and travel-agent profiles (FR-GUEST-013, BR-027)."""

    __tablename__ = "companies"

    hotel_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("hotels.id", ondelete="RESTRICT"), nullable=False
    )
    code: Mapped[str] = mapped_column(String(30), nullable=False)
    name_en: Mapped[str] = mapped_column(String(200), nullable=False)
    name_km: Mapped[str | None] = mapped_column(String(200), nullable=True)
    company_type: Mapped[str] = mapped_column(String(30), default="CORPORATE", nullable=False)
    tax_id: Mapped[str | None] = mapped_column(String(60), nullable=True)
    contact_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    phone: Mapped[str | None] = mapped_column(String(40), nullable=True)
    email: Mapped[str | None] = mapped_column(String(160), nullable=True)
    address: Mapped[str | None] = mapped_column(Text, nullable=True)
    credit_limit: Mapped[Decimal] = mapped_column(
        Numeric(14, 2), default=Decimal("0.00"), nullable=False
    )
    payment_terms_days: Mapped[int] = mapped_column(SmallInteger, default=30, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    __table_args__ = (UniqueConstraint("hotel_id", "code", name="uq_company_code"),)


class Guest(Base, UUIDPrimaryKeyMixin, AuditTimestampMixin):
    __tablename__ = "guests"

    hotel_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("hotels.id", ondelete="RESTRICT"), nullable=False
    )
    title: Mapped[str | None] = mapped_column(String(20), nullable=True)
    first_name: Mapped[str] = mapped_column(String(100), nullable=False)
    last_name: Mapped[str] = mapped_column(String(100), nullable=False)
    name_km: Mapped[str | None] = mapped_column(String(200), nullable=True)
    gender: Mapped[str | None] = mapped_column(String(20), nullable=True)
    date_of_birth: Mapped[date | None] = mapped_column(Date, nullable=True)
    nationality: Mapped[str | None] = mapped_column(String(3), nullable=True)
    phone_e164: Mapped[str | None] = mapped_column(String(40), nullable=True)
    email: Mapped[str | None] = mapped_column(String(160), nullable=True)
    address_json: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    preferred_language: Mapped[str] = mapped_column(String(5), default="en", nullable=False)
    company_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("companies.id", ondelete="RESTRICT"), nullable=True
    )
    portal_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), unique=True, nullable=True
    )
    vip_flag: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    restricted_flag: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="ACTIVE", nullable=False)
    merged_into_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("guests.id", ondelete="RESTRICT"), nullable=True
    )

    identifications: Mapped[list[GuestIdentification]] = relationship(
        back_populates="guest", cascade="all, delete-orphan", lazy="selectin"
    )
    preferences: Mapped[list[GuestPreference]] = relationship(
        back_populates="guest", cascade="all, delete-orphan", lazy="selectin"
    )
    notes: Mapped[list[GuestNote]] = relationship(
        back_populates="guest", cascade="all, delete-orphan", lazy="selectin"
    )

    __table_args__ = (
        CheckConstraint(
            "status IN ('ACTIVE', 'MERGED', 'ANONYMISED')", name="ck_guest_status"
        ),
        Index("ix_guests_phone", "hotel_id", "phone_e164"),
        Index("ix_guests_email", "hotel_id", "email"),
        Index("ix_guests_name", "hotel_id", "last_name", "first_name"),
    )


class GuestIdentification(Base, UUIDPrimaryKeyMixin, AuditTimestampMixin):
    """Encrypted guest ID documents (BR-022, FR-GUEST-002..004)."""

    __tablename__ = "guest_identifications"

    hotel_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("hotels.id", ondelete="RESTRICT"), nullable=False
    )
    guest_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("guests.id", ondelete="RESTRICT"), nullable=False
    )
    id_type: Mapped[str] = mapped_column(String(30), nullable=False)
    id_number_enc: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    id_number_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    id_last4: Mapped[str] = mapped_column(String(4), nullable=False)
    issuing_country: Mapped[str | None] = mapped_column(String(3), nullable=True)
    expiry_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    scan_file_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("stored_files.id", ondelete="RESTRICT"), nullable=True
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    guest: Mapped[Guest] = relationship(back_populates="identifications")

    __table_args__ = (
        Index("ix_guest_id_hash", "hotel_id", "id_type", "id_number_hash"),
    )


class GuestPreference(Base, UUIDPrimaryKeyMixin, AuditTimestampMixin):
    __tablename__ = "guest_preferences"

    guest_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("guests.id", ondelete="CASCADE"), nullable=False
    )
    category: Mapped[str] = mapped_column(String(40), nullable=False)
    value: Mapped[str] = mapped_column(String(200), nullable=False)

    guest: Mapped[Guest] = relationship(back_populates="preferences")


class GuestNote(Base, UUIDPrimaryKeyMixin, AuditTimestampMixin):
    __tablename__ = "guest_notes"

    guest_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("guests.id", ondelete="CASCADE"), nullable=False
    )
    author_name: Mapped[str] = mapped_column(String(120), nullable=False)
    note: Mapped[str] = mapped_column(Text, nullable=False)
    is_alert: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    guest: Mapped[Guest] = relationship(back_populates="notes")


class Group(Base, UUIDPrimaryKeyMixin, AuditTimestampMixin):
    """Group master & billing arrangement (FR-RES-004, BR-031)."""

    __tablename__ = "groups"

    hotel_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("hotels.id", ondelete="RESTRICT"), nullable=False
    )
    code: Mapped[str] = mapped_column(String(30), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    contact_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    contact_phone: Mapped[str | None] = mapped_column(String(40), nullable=True)
    contact_email: Mapped[str | None] = mapped_column(String(160), nullable=True)
    company_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("companies.id", ondelete="RESTRICT"), nullable=True
    )
    billing_arrangement: Mapped[str] = mapped_column(
        String(20), default="INDIVIDUAL", nullable=False
    )
    release_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="ACTIVE", nullable=False)

    __table_args__ = (
        UniqueConstraint("hotel_id", "code", name="uq_group_code"),
        CheckConstraint(
            "billing_arrangement IN ('INDIVIDUAL', 'MASTER', 'SPLIT')",
            name="ck_group_billing",
        ),
    )


class GroupBlock(Base, UUIDPrimaryKeyMixin, AuditTimestampMixin):
    __tablename__ = "group_blocks"

    hotel_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("hotels.id", ondelete="RESTRICT"), nullable=False
    )
    group_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("groups.id", ondelete="CASCADE"), nullable=False
    )
    room_type_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("room_types.id", ondelete="RESTRICT"), nullable=False
    )
    night: Mapped[date] = mapped_column(Date, nullable=False)
    rooms_held: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    rooms_picked: Mapped[int] = mapped_column(SmallInteger, default=0, nullable=False)
    released: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


class Reservation(Base, UUIDPrimaryKeyMixin, AuditTimestampMixin):
    __tablename__ = "reservations"

    hotel_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("hotels.id", ondelete="RESTRICT"), nullable=False
    )
    booking_ref: Mapped[str] = mapped_column(String(12), unique=True, nullable=False)
    primary_guest_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("guests.id", ondelete="RESTRICT"), nullable=False
    )
    group_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("groups.id", ondelete="RESTRICT"), nullable=True
    )
    company_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("companies.id", ondelete="RESTRICT"), nullable=True
    )
    status: Mapped[str] = mapped_column(String(20), default="CONFIRMED", nullable=False)
    booking_type: Mapped[str] = mapped_column(String(20), default="STANDARD", nullable=False)
    is_complimentary: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_house_use: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    complimentary_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    source: Mapped[str] = mapped_column(String(30), default="PHONE", nullable=False)
    market_segment: Mapped[str] = mapped_column(String(30), default="LEISURE", nullable=False)
    expected_arrival_time: Mapped[str | None] = mapped_column(String(5), nullable=True)
    early_arrival_requested: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    late_departure_requested: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    option_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    hold_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    cancellation_policy_snapshot: Mapped[dict[str, Any]] = mapped_column(
        JSONB, default=dict, nullable=False
    )
    special_requests: Mapped[str | None] = mapped_column(Text, nullable=True)
    discount_percent: Mapped[Decimal] = mapped_column(
        Numeric(6, 2), default=Decimal("0.00"), nullable=False
    )
    discount_status: Mapped[str] = mapped_column(String(20), default="NONE", nullable=False)
    discount_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    estimated_total: Mapped[Decimal] = mapped_column(
        Numeric(14, 2), default=Decimal("0.00"), nullable=False
    )
    cancel_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    cancellation_fee: Mapped[Decimal] = mapped_column(
        Numeric(14, 2), default=Decimal("0.00"), nullable=False
    )
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    cancelled_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)

    rooms: Mapped[list[ReservationRoom]] = relationship(
        back_populates="reservation", cascade="all, delete-orphan", lazy="selectin"
    )

    __table_args__ = (
        CheckConstraint(
            "status IN ('TENTATIVE', 'HOLD', 'CONFIRMED', 'GUARANTEED', 'CHECKED_IN', 'CHECKED_OUT', 'CANCELLED', 'NO_SHOW')",
            name="ck_res_status",
        ),
        Index("ix_res_hotel_status", "hotel_id", "status"),
    )


class ReservationRoom(Base, UUIDPrimaryKeyMixin, AuditTimestampMixin):
    __tablename__ = "reservation_rooms"

    hotel_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("hotels.id", ondelete="RESTRICT"), nullable=False
    )
    reservation_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("reservations.id", ondelete="CASCADE"), nullable=False
    )
    room_type_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("room_types.id", ondelete="RESTRICT"), nullable=False
    )
    rate_plan_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("rate_plans.id", ondelete="RESTRICT"), nullable=False
    )
    arrival: Mapped[date] = mapped_column(Date, nullable=False)
    departure: Mapped[date] = mapped_column(Date, nullable=False)
    adults: Mapped[int] = mapped_column(SmallInteger, default=1, nullable=False)
    children: Mapped[int] = mapped_column(SmallInteger, default=0, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="CONFIRMED", nullable=False)
    rate_locked: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    estimated_line_total: Mapped[Decimal] = mapped_column(
        Numeric(14, 2), default=Decimal("0.00"), nullable=False
    )

    reservation: Mapped[Reservation] = relationship(back_populates="rooms")
    nights: Mapped[list[ReservationRoomNight]] = relationship(
        back_populates="reservation_room", cascade="all, delete-orphan", lazy="selectin"
    )

    __table_args__ = (
        CheckConstraint("departure > arrival", name="ck_res_room_dates"),
        CheckConstraint("adults > 0 AND children >= 0", name="ck_res_room_occ"),
        Index("ix_res_rooms_arrival", "hotel_id", "arrival"),
        Index("ix_res_rooms_departure", "hotel_id", "departure"),
        Index("ix_res_rooms_status", "hotel_id", "status"),
    )


class ReservationRoomNight(Base):
    __tablename__ = "reservation_room_nights"

    reservation_room_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("reservation_rooms.id", ondelete="CASCADE"), primary_key=True
    )
    night: Mapped[date] = mapped_column(Date, primary_key=True)
    rate_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    extra_person_amount: Mapped[Decimal] = mapped_column(
        Numeric(14, 2), default=Decimal("0.00"), nullable=False
    )
    discount_amount: Mapped[Decimal] = mapped_column(
        Numeric(14, 2), default=Decimal("0.00"), nullable=False
    )
    posted_charge_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)

    reservation_room: Mapped[ReservationRoom] = relationship(back_populates="nights")

    __table_args__ = (
        CheckConstraint(
            "discount_amount <= rate_amount + extra_person_amount",
            name="ck_night_discount_le_gross",
        ),
    )


class RoomAssignment(Base, UUIDPrimaryKeyMixin):
    """Physical room assignment with GiST exclusion constraint preventing double booking (BR-003)."""

    __tablename__ = "room_assignments"

    hotel_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("hotels.id", ondelete="RESTRICT"), nullable=False
    )
    reservation_room_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("reservation_rooms.id", ondelete="CASCADE"), nullable=False
    )
    room_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("rooms.id", ondelete="RESTRICT"), nullable=False
    )
    stay_range: Mapped[Any] = mapped_column(DATERANGE, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    assigned_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    assigned_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )

    __table_args__ = (
        ExcludeConstraint(
            ("room_id", "="),
            ("stay_range", "&&"),
            where=text("is_active = true"),
            using="gist",
            name="excl_active_room_assignment",
        ),
        Index("ix_room_assign_res_room", "reservation_room_id", "is_active"),
    )


class ReservationGuest(Base):
    __tablename__ = "reservation_guests"

    reservation_room_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("reservation_rooms.id", ondelete="CASCADE"), primary_key=True
    )
    guest_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("guests.id", ondelete="RESTRICT"), primary_key=True
    )


class ReservationStatusHistory(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "reservation_status_history"

    reservation_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("reservations.id", ondelete="CASCADE"), nullable=False
    )
    from_status: Mapped[str | None] = mapped_column(String(20), nullable=True)
    to_status: Mapped[str] = mapped_column(String(20), nullable=False)
    changes_json: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    changed_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    changed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )


class CheckIn(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "check_ins"

    hotel_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("hotels.id", ondelete="RESTRICT"), nullable=False
    )
    reservation_room_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("reservation_rooms.id", ondelete="RESTRICT"), nullable=False
    )
    room_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("rooms.id", ondelete="RESTRICT"), nullable=False
    )
    checked_in_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
    checked_in_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    early_checkin_fee: Mapped[Decimal] = mapped_column(
        Numeric(14, 2), default=Decimal("0.00"), nullable=False
    )
    early_checkin_waived: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    deposit_override_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    undone_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    undone_reason: Mapped[str | None] = mapped_column(Text, nullable=True)


class CheckOut(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "check_outs"

    hotel_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("hotels.id", ondelete="RESTRICT"), nullable=False
    )
    reservation_room_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("reservation_rooms.id", ondelete="RESTRICT"), nullable=False
    )
    room_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("rooms.id", ondelete="RESTRICT"), nullable=False
    )
    checked_out_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
    checked_out_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    late_checkout_fee: Mapped[Decimal] = mapped_column(
        Numeric(14, 2), default=Decimal("0.00"), nullable=False
    )
    late_checkout_waived: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_early_departure: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    undone_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    undone_reason: Mapped[str | None] = mapped_column(Text, nullable=True)


class RoomMove(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "room_moves"

    hotel_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("hotels.id", ondelete="RESTRICT"), nullable=False
    )
    reservation_room_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("reservation_rooms.id", ondelete="RESTRICT"), nullable=False
    )
    from_room_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("rooms.id", ondelete="RESTRICT"), nullable=False
    )
    to_room_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("rooms.id", ondelete="RESTRICT"), nullable=False
    )
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    moved_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
    moved_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
