from datetime import date, datetime
from uuid import UUID, uuid4

from sqlalchemy import Date, DateTime, ForeignKey, ForeignKeyConstraint, String, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Vendor(Base):
    __tablename__ = "project_vendors"
    __table_args__ = (
        UniqueConstraint("project_id", "id"),
        UniqueConstraint("project_id", "provider_user_id", name="uq_project_vendors_provider"),
    )

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    project_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    provider_user_id: Mapped[UUID | None] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("vendor_profiles.user_id", ondelete="SET NULL"))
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
