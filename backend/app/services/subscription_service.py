from calendar import monthrange
from datetime import datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy.orm import Session

from app.models.billing import CustomerSubscription
from app.models.project import Project
from app.models.project_member import ProjectMember
from app.models.subscription_reminder import SubscriptionReminder
from app.core.config import settings
from app.services.entitlement_service import EARLY_ACCESS_ENTITLEMENT_KEY, active_entitlements


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def comparable_time(value: datetime) -> datetime:
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


EXPIRING_SOON_DAYS = 7


def add_calendar_months(value: datetime, months: int = 1) -> datetime:
    month_index = value.month - 1 + months
    year = value.year + month_index // 12
    month = month_index % 12 + 1
    day = min(value.day, monthrange(year, month)[1])
    return value.replace(year=year, month=month, day=day)


def subscription_lifecycle_status(subscription: CustomerSubscription, *, now: datetime | None = None) -> str:
    current = now or now_utc()
    if subscription.status in {"CANCELLED", "SUSPENDED", "EXPIRED", "FAILED"}:
        return subscription.status
    period_end = comparable_time(subscription.current_period_end) if subscription.current_period_end else None
    if period_end and period_end <= current:
        return "EXPIRED"
    if subscription.status == "PAST_DUE":
        return "PAST_DUE"
    if period_end and period_end <= current + timedelta(days=EXPIRING_SOON_DAYS):
        return "EXPIRING_SOON"
    if subscription.status == "ACTIVE":
        return "ACTIVE"
    return "PENDING"


def subscription_is_write_active(subscription: CustomerSubscription, *, now: datetime | None = None) -> bool:
    current = now or now_utc()
    lifecycle = subscription_lifecycle_status(subscription, now=current)
    if lifecycle in {"ACTIVE", "EXPIRING_SOON"}:
        return True
    if lifecycle == "PAST_DUE" and subscription.current_period_end:
        return comparable_time(subscription.current_period_end) + timedelta(days=settings.billing_grace_period_days) > current
    return False


def require_project_write_access(db: Session, membership: ProjectMember) -> None:
    project = db.query(Project).filter(Project.id == membership.project_id).first()
    if not project:
        return
    if settings.billing_mode == "disabled" and active_entitlements(db, project.customer_account_id, EARLY_ACCESS_ENTITLEMENT_KEY):
        return
    subscriptions = (
        db.query(CustomerSubscription)
        .filter(CustomerSubscription.customer_account_id == project.customer_account_id)
        .order_by(CustomerSubscription.created_at.desc())
        .all()
    )
    if not subscriptions or any(subscription_is_write_active(subscription) for subscription in subscriptions):
        return
    from fastapi import HTTPException, status

    raise HTTPException(
        status_code=status.HTTP_402_PAYMENT_REQUIRED,
        detail={
            "code": "SUBSCRIPTION_READ_ONLY",
            "message": "Your subscription has expired. Your event data is safe to view, but changes are paused until you renew.",
        },
    )


def expire_due_subscriptions(db: Session, *, now: datetime | None = None) -> list[UUID]:
    current = now or now_utc()
    expired_ids: list[UUID] = []
    subscriptions = (
        db.query(CustomerSubscription)
        .filter(CustomerSubscription.status.in_(["ACTIVE", "PAST_DUE"]), CustomerSubscription.current_period_end.isnot(None), CustomerSubscription.current_period_end <= current)
        .with_for_update()
        .all()
    )
    for subscription in subscriptions:
        if subscription.status == "EXPIRED":
            continue
        subscription.status = "EXPIRED"
        subscription.ended_at = subscription.ended_at or current
        subscription.updated_at = current
        from app.services.billing_service import deactivate_subscription_entitlements

        deactivate_subscription_entitlements(db, subscription)
        expired_ids.append(subscription.id)
    db.flush()
    return expired_ids


def create_due_subscription_reminders(db: Session, *, now: datetime | None = None) -> list[SubscriptionReminder]:
    current = now or now_utc()
    reminders: list[SubscriptionReminder] = []
    subscriptions = db.query(CustomerSubscription).filter(CustomerSubscription.current_period_end.isnot(None)).all()
    for subscription in subscriptions:
        period_end = comparable_time(subscription.current_period_end)
        days_until_expiry = (period_end - current).total_seconds() / 86400
        codes: list[str] = []
        if 0 < days_until_expiry <= 7:
            codes.append("SEVEN_DAYS")
        if 0 < days_until_expiry <= 3:
            codes.append("THREE_DAYS")
        if 0 < days_until_expiry <= 1:
            codes.append("ONE_DAY")
        if days_until_expiry <= 0:
            codes.extend(["EXPIRY_DAY", "AFTER_EXPIRY"])
        for code in codes:
            existing = (
                db.query(SubscriptionReminder)
                .filter(
                    SubscriptionReminder.subscription_id == subscription.id,
                    SubscriptionReminder.reminder_code == code,
                    SubscriptionReminder.period_end == subscription.current_period_end,
                )
                .first()
            )
            if existing:
                continue
            reminder = SubscriptionReminder(
                subscription_id=subscription.id,
                customer_account_id=subscription.customer_account_id,
                reminder_code=code,
                period_end=subscription.current_period_end,
            )
            db.add(reminder)
            reminders.append(reminder)
    db.flush()
    return reminders
