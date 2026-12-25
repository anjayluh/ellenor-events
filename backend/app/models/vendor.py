from datetime import date, datetime
from uuid import UUID, uuid4

from sqlalchemy import JSON, Date, DateTime, ForeignKey, ForeignKeyConstraint, String, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class SupplierIdentity(Base):
    __tablename__ = "supplier_identities"
    __table_args__ = (UniqueConstraint("customer_account_id", "provider_user_id"),)

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    customer_account_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("customer_accounts.id"), index=True)
    provider_user_id: Mapped[UUID | None] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("vendor_profiles.user_id"))
    merged_into_id: Mapped[UUID | None] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("supplier_identities.id"))
    name: Mapped[str] = mapped_column(String(180))
    category: Mapped[str] = mapped_column(String(80))
    aliases: Mapped[list[str]] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class SupplierClaimInvite(Base):
    __tablename__ = "supplier_claim_invites"
    __table_args__ = (ForeignKeyConstraint(["project_id", "vendor_id"], ["project_vendors.project_id", "project_vendors.id"]),)

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    supplier_identity_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("supplier_identities.id"), index=True)
    project_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True))
    vendor_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True))
    invited_email: Mapped[str] = mapped_column(String)
    token_hash: Mapped[str] = mapped_column(String, unique=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    created_by: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("users.id"))
    claimed_by: Mapped[UUID | None] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("users.id"))
    claimed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Vendor(Base):
    __tablename__ = "project_vendors"
    __table_args__ = (
        UniqueConstraint("project_id", "id"),
        UniqueConstraint("project_id", "provider_user_id", name="uq_project_vendors_provider"),
    )

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    project_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    provider_user_id: Mapped[UUID | None] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("vendor_profiles.user_id", ondelete="SET NULL"))
    supplier_identity_id: Mapped[UUID | None] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("supplier_identities.id"))
    name: Mapped[str] = mapped_column(String)
    category: Mapped[str] = mapped_column(String)
    contact_person: Mapped[str | None] = mapped_column(String, nullable=True)
    phone: Mapped[str | None] = mapped_column(String, nullable=True)
    email: Mapped[str | None] = mapped_column(String, nullable=True)
    address: Mapped[str | None] = mapped_column(Text, nullable=True)
    website: Mapped[str | None] = mapped_column(Text, nullable=True)
    service_description: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String, default="SHORTLISTED")
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    event_day_contact: Mapped[str | None] = mapped_column(String, nullable=True)
    booking_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class VendorFunction(Base):
    __tablename__ = "project_vendor_functions"
    __table_args__ = (
        ForeignKeyConstraint(["project_id", "vendor_id"], ["project_vendors.project_id", "project_vendors.id"], ondelete="CASCADE"),
        ForeignKeyConstraint(["project_id", "function_id"], ["project_functions.project_id", "project_functions.id"], ondelete="CASCADE"),
    )

    project_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True))
    vendor_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True)
    function_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True)


class VendorSpace(Base):
    __tablename__ = "project_vendor_spaces"

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    project_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True))
    vendor_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True))
    name: Mapped[str] = mapped_column(String(180))
    description: Mapped[str | None] = mapped_column(Text)
    capacity: Mapped[int | None]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
