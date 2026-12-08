from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import DateTime, ForeignKey, String, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class SubscriptionReminder(Base):
    __tablename__ = "subscription_reminders"
    __table_args__ = (UniqueConstraint("subscription_id", "reminder_code", "period_end", name="uq_subscription_reminder_period"),)

    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    subscription_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("customer_subscriptions.id", ondelete="CASCADE"), index=True)
    customer_account_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("customer_accounts.id", ondelete="CASCADE"), index=True)
    reminder_code: Mapped[str] = mapped_column(String, index=True)
    period_end: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    acknowledged_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
