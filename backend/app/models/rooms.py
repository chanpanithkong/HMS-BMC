from __future__ import annotations

import uuid
from datetime import date
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY, DATERANGE, ExcludeConstraint, JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import AuditTimestampMixin, UUIDPrimaryKeyMixin


class Building(Base, UUIDPrimaryKeyMixin, AuditTimestampMixin):
    __tablename__ = "buildings"

    hotel_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("hotels.id", ondelete="RESTRICT"), nullable=False
    )
    code: Mapped[str] = mapped_column(String(20), nullable=False)
    name_en: Mapped[str] = mapped_column(String(120), nullable=False)
    name_km: Mapped[str | None] = mapped_column(String(120), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    __table_args__ = (UniqueConstraint("hotel_id", "code", name="uq_building_code"),)


class Floor(Base, UUIDPrimaryKeyMixin, AuditTimestampMixin):
    __tablename__ = "floors"

    hotel_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("hotels.id", ondelete="RESTRICT"), nullable=False
    )
    building_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("buildings.id", ondelete="RESTRICT"), nullable=False
    )
    floor_number: Mapped[int] = mapped_column(Integer, nullable=False)
    name_en: Mapped[str] = mapped_column(String(120), nullable=False)
    name_km: Mapped[str | None] = mapped_column(String(120), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    __table_args__ = (
        UniqueConstraint("building_id", "floor_number", name="uq_building_floor_num"),
    )


class Amenity(Base, UUIDPrimaryKeyMixin, AuditTimestampMixin):
    __tablename__ = "amenities"

    hotel_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("hotels.id", ondelete="RESTRICT"), nullable=False
    )
    code: Mapped[str] = mapped_column(String(30), nullable=False)
    name_en: Mapped[str] = mapped_column(String(120), nullable=False)
    name_km: Mapped[str | None] = mapped_column(String(120), nullable=True)
    category: Mapped[str] = mapped_column(String(40), default="GENERAL", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    __table_args__ = (UniqueConstraint("hotel_id", "code", name="uq_amenity_code"),)


class RoomType(Base, UUIDPrimaryKeyMixin, AuditTimestampMixin):
    __tablename__ = "room_types"

    hotel_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("hotels.id", ondelete="RESTRICT"), nullable=False
    )
    code: Mapped[str] = mapped_column(String(20), nullable=False)
    name_en: Mapped[str] = mapped_column(String(120), nullable=False)
    name_km: Mapped[str | None] = mapped_column(String(120), nullable=True)
    category: Mapped[str] = mapped_column(String(40), default="STANDARD", nullable=False)
    description_en: Mapped[str | None] = mapped_column(Text, nullable=True)
    description_km: Mapped[str | None] = mapped_column(Text, nullable=True)
    base_occupancy: Mapped[int] = mapped_column(SmallInteger, default=2, nullable=False)
    max_adults: Mapped[int] = mapped_column(SmallInteger, default=2, nullable=False)
    max_children: Mapped[int] = mapped_column(SmallInteger, default=1, nullable=False)
    max_occupancy: Mapped[int] = mapped_column(SmallInteger, default=3, nullable=False)
    max_extra_beds: Mapped[int] = mapped_column(SmallInteger, default=1, nullable=False)
    overbook_limit: Mapped[int] = mapped_column(SmallInteger, default=0, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    beds: Mapped[list[RoomTypeBed]] = relationship(
        back_populates="room_type", cascade="all, delete-orphan", lazy="selectin"
    )

    __table_args__ = (
        UniqueConstraint("hotel_id", "code", name="uq_room_type_code"),
        CheckConstraint("max_adults > 0 AND max_children >= 0", name="ck_rt_capacity"),
        CheckConstraint("max_occupancy >= max_adults", name="ck_rt_max_occ"),
        CheckConstraint("max_extra_beds >= 0 AND overbook_limit >= 0", name="ck_rt_extra"),
    )


class RoomTypeBed(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "room_type_beds"

    room_type_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("room_types.id", ondelete="CASCADE"), nullable=False
    )
    bed_type: Mapped[str] = mapped_column(String(40), nullable=False)
    quantity: Mapped[int] = mapped_column(SmallInteger, default=1, nullable=False)

    room_type: Mapped[RoomType] = relationship(back_populates="beds")


class RoomTypeAmenity(Base):
    __tablename__ = "room_type_amenities"

    room_type_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("room_types.id", ondelete="CASCADE"), primary_key=True
    )
    amenity_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("amenities.id", ondelete="CASCADE"), primary_key=True
    )


class Room(Base, UUIDPrimaryKeyMixin, AuditTimestampMixin):
    """Room with 3 independent status dimensions (Section 6.1, BR-028)."""

    __tablename__ = "rooms"

    hotel_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("hotels.id", ondelete="RESTRICT"), nullable=False
    )
    room_number: Mapped[str] = mapped_column(String(16), nullable=False)
    room_type_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("room_types.id", ondelete="RESTRICT"), nullable=False
    )
    floor_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("floors.id", ondelete="RESTRICT"), nullable=False
    )
    inventory_status: Mapped[str] = mapped_column(String(20), default="ACTIVE", nullable=False)
    housekeeping_status: Mapped[str] = mapped_column(String(20), default="CLEAN", nullable=False)
    occupancy_status: Mapped[str] = mapped_column(String(20), default="VACANT", nullable=False)
    dnd_flag: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    refused_service_flag: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    features: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    __table_args__ = (
        UniqueConstraint("hotel_id", "room_number", name="uq_room_number"),
        CheckConstraint(
            "inventory_status IN ('ACTIVE', 'OOS', 'OOO', 'INACTIVE')",
            name="ck_room_inv_status",
        ),
        CheckConstraint(
            "housekeeping_status IN ('DIRTY', 'CLEANING', 'CLEAN', 'INSPECTED')",
            name="ck_room_hk_status",
        ),
        CheckConstraint(
            "occupancy_status IN ('VACANT', 'OCCUPIED')",
            name="ck_room_occ_status",
        ),
    )


class RoomBlock(Base, UUIDPrimaryKeyMixin, AuditTimestampMixin):
    """OOO / OOS / HOLD / HOUSE_USE block with GiST exclusion constraint (BR-019)."""

    __tablename__ = "room_blocks"

    hotel_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("hotels.id", ondelete="RESTRICT"), nullable=False
    )
    room_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("rooms.id", ondelete="RESTRICT"), nullable=False
    )
    block_type: Mapped[str] = mapped_column(String(20), nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    block_range: Mapped[Any] = mapped_column(DATERANGE, nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    work_order_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="ACTIVE", nullable=False)

    __table_args__ = (
        CheckConstraint(
            "block_type IN ('OOO', 'OOS', 'HOLD', 'HOUSE_USE')", name="ck_block_type"
        ),
        CheckConstraint("end_date > start_date", name="ck_block_dates"),
        CheckConstraint("status IN ('ACTIVE', 'RELEASED')", name="ck_block_status"),
        ExcludeConstraint(
            ("room_id", "="),
            ("block_range", "&&"),
            where=text("status = 'ACTIVE'"),
            using="gist",
            name="excl_active_room_block",
        ),
    )


class Policy(Base, UUIDPrimaryKeyMixin, AuditTimestampMixin):
    """Configurable deposit, cancellation, no-show, early/late policies (FR-CFG-009)."""

    __tablename__ = "policies"

    hotel_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("hotels.id", ondelete="RESTRICT"), nullable=False
    )
    policy_type: Mapped[str] = mapped_column(String(30), nullable=False)
    code: Mapped[str] = mapped_column(String(40), nullable=False)
    name_en: Mapped[str] = mapped_column(String(120), nullable=False)
    name_km: Mapped[str | None] = mapped_column(String(120), nullable=True)
    rules_json: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    __table_args__ = (
        UniqueConstraint("hotel_id", "code", name="uq_policy_code"),
        CheckConstraint(
            "policy_type IN ('CANCELLATION', 'DEPOSIT', 'NO_SHOW', 'EARLY_LATE')",
            name="ck_policy_type",
        ),
    )


class RatePlan(Base, UUIDPrimaryKeyMixin, AuditTimestampMixin):
    __tablename__ = "rate_plans"

    hotel_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("hotels.id", ondelete="RESTRICT"), nullable=False
    )
    code: Mapped[str] = mapped_column(String(30), nullable=False)
    name_en: Mapped[str] = mapped_column(String(120), nullable=False)
    name_km: Mapped[str | None] = mapped_column(String(120), nullable=True)
    currency: Mapped[str] = mapped_column(String(3), default="USD", nullable=False)
    meal_plan: Mapped[str] = mapped_column(String(30), default="ROOM_ONLY", nullable=False)
    cancellation_policy_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("policies.id", ondelete="RESTRICT"), nullable=True
    )
    deposit_policy_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("policies.id", ondelete="RESTRICT"), nullable=True
    )
    is_public: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    __table_args__ = (UniqueConstraint("hotel_id", "code", name="uq_rate_plan_code"),)


class RoomRate(Base, UUIDPrimaryKeyMixin, AuditTimestampMixin):
    """Typed rates: STANDARD, WEEKEND, SEASON, SPECIAL_DATE (BR-010, BR-011)."""

    __tablename__ = "room_rates"

    hotel_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("hotels.id", ondelete="RESTRICT"), nullable=False
    )
    rate_plan_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("rate_plans.id", ondelete="RESTRICT"), nullable=False
    )
    room_type_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("room_types.id", ondelete="RESTRICT"), nullable=False
    )
    rate_kind: Mapped[str] = mapped_column(String(20), nullable=False)
    valid_from: Mapped[date | None] = mapped_column(Date, nullable=True)
    valid_to: Mapped[date | None] = mapped_column(Date, nullable=True)
    valid_range: Mapped[Any | None] = mapped_column(DATERANGE, nullable=True)
    weekdays: Mapped[list[int] | None] = mapped_column(ARRAY(SmallInteger), nullable=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    label: Mapped[str | None] = mapped_column(String(100), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    __table_args__ = (
        CheckConstraint(
            "rate_kind IN ('STANDARD', 'WEEKEND', 'SEASON', 'SPECIAL_DATE')",
            name="ck_rate_kind",
        ),
        CheckConstraint("amount >= 0", name="ck_rate_amount_nonneg"),
        ExcludeConstraint(
            ("rate_plan_id", "="),
            ("room_type_id", "="),
            ("rate_kind", "="),
            ("valid_range", "&&"),
            where=text("is_active = true AND valid_range IS NOT NULL"),
            using="gist",
            name="excl_room_rate_date_overlap",
        ),
    )


class ExtraPersonRate(Base, UUIDPrimaryKeyMixin, AuditTimestampMixin):
    __tablename__ = "extra_person_rates"

    hotel_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("hotels.id", ondelete="RESTRICT"), nullable=False
    )
    rate_plan_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("rate_plans.id", ondelete="RESTRICT"), nullable=False
    )
    room_type_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("room_types.id", ondelete="RESTRICT"), nullable=False
    )
    adult_rate: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0.00"), nullable=False)
    child_rate: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0.00"), nullable=False)

    __table_args__ = (
        UniqueConstraint("rate_plan_id", "room_type_id", name="uq_extra_person_rate"),
        CheckConstraint("adult_rate >= 0 AND child_rate >= 0", name="ck_extra_person_nonneg"),
    )


class RoomTypeInventory(Base):
    """Per-night lockable inventory counters (Section 6.2, Section 10.8, BR-004)."""

    __tablename__ = "room_type_inventory"

    room_type_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("room_types.id", ondelete="RESTRICT"), primary_key=True
    )
    night: Mapped[date] = mapped_column(Date, primary_key=True)
    hotel_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("hotels.id", ondelete="RESTRICT"), nullable=False
    )
    sellable: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    committed: Mapped[int] = mapped_column(SmallInteger, default=0, nullable=False)
    overbook_limit: Mapped[int] = mapped_column(SmallInteger, default=0, nullable=False)

    __table_args__ = (
        CheckConstraint("sellable >= 0 AND committed >= 0", name="ck_rti_nonneg"),
        CheckConstraint(
            "committed <= sellable + overbook_limit", name="ck_rti_capacity"
        ),
        Index("ix_rti_hotel_night", "hotel_id", "night"),
    )
