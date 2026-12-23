from datetime import date, datetime
from uuid import UUID, uuid4

from sqlalchemy import Date, DateTime, ForeignKey, ForeignKeyConstraint, Integer, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class ProjectFunction(Base):
    __tablename__ = "project_functions"
    __table_args__ = (UniqueConstraint("project_id", "id"),)

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    project_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(160))
    function_type: Mapped[str] = mapped_column(String(80))
    event_date: Mapped[date | None] = mapped_column(Date)
    starts_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    ends_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    venue: Mapped[str | None] = mapped_column(String(240))
    position: Mapped[int] = mapped_column(Integer, default=0)


class ProjectFunctionGuest(Base):
    __tablename__ = "project_function_guests"
    __table_args__ = (
        ForeignKeyConstraint(["project_id", "function_id"], ["project_functions.project_id", "project_functions.id"], ondelete="CASCADE"),
        ForeignKeyConstraint(["project_id", "guest_id"], ["project_guests.project_id", "project_guests.id"], ondelete="CASCADE"),
        ForeignKeyConstraint(
            ["project_id", "guest_id", "invitation_id"],
            ["project_guest_invitations.project_id", "project_guest_invitations.project_guest_id", "project_guest_invitations.id"],
            deferrable=True, initially="DEFERRED",
        ),
    )

    project_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), index=True)
    function_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True)
    guest_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True)
    invitation_id: Mapped[UUID | None] = mapped_column(PG_UUID(as_uuid=True), index=True)
    invitation_status: Mapped[str] = mapped_column(String(16), default="INVITED")
    rsvp_status: Mapped[str] = mapped_column(String(16), default="PENDING")
    attendance_status: Mapped[str] = mapped_column(String(16), default="NOT_RECORDED")
    requirements: Mapped[str | None] = mapped_column(String(500))
    responded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
