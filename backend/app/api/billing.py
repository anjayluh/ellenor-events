import hmac
import logging
from uuid import UUID

from fastapi import APIRouter, Depends, Request, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dependencies import CurrentUser, get_current_user
from app.core.config import settings
from app.db.session import get_db
from app.models.billing import CustomerSubscription, PaymentTransaction
from app.models.subscription_reminder import SubscriptionReminder
from app.models.catalog import PackagePlan
from app.models.customer_account import AccountEntitlement
from app.schemas.billing import (
    BillingOverview,
    CheckoutCreate,
    CheckoutRead,
    CheckoutStatusRead,
    CustomerSubscriptionRead,
    FlutterwaveWebhookRead,
    MarketingAccessTokenRedeem,
    PaymentTransactionRead,
    RenewalCreate,
    SubscriptionReminderRead,
    SubscriptionCancelRequest,
)
from app.services.billing_service import (
    cancel_subscription,
    create_checkout,
    list_account_payments,
    list_account_subscriptions,
    process_provider_webhook,
    create_renewal_checkout,
    redeem_marketing_access_token,
    require_account_owner,
)
from app.services.customer_account_service import list_user_account_memberships
from app.services.entitlement_service import EARLY_ACCESS_ENTITLEMENT_KEY, active_entitlements
from app.services.payment_provider import get_payment_provider
from app.services.subscription_service import create_due_subscription_reminders, expire_due_subscriptions, subscription_lifecycle_status

router = APIRouter()
logger = logging.getLogger("ellenor_events.billing")


def serialize_payment(transaction: PaymentTransaction) -> PaymentTransactionRead:
    return PaymentTransactionRead.model_validate(transaction)


def subscription_entitlement_summary(db: Session, subscription: CustomerSubscription) -> list[dict]:
    entitlements = db.query(AccountEntitlement).filter(AccountEntitlement.customer_account_id == subscription.customer_account_id).all()
    return [
        {
            "key": entitlement.key,
            "quantity": entitlement.quantity,
            "used_quantity": entitlement.used_quantity,
            "status": entitlement.status,
            "expires_at": entitlement.expires_at,
            "source": (entitlement.metadata_json or {}).get("source"),
        }
        for entitlement in entitlements
        if (entitlement.metadata_json or {}).get("subscription_id") == str(subscription.id)
    ]


def serialize_subscription(subscription: CustomerSubscription, db: Session) -> CustomerSubscriptionRead:
    package = db.query(PackagePlan).filter(PackagePlan.id == subscription.package_plan_id).first()
    lifecycle_status = subscription_lifecycle_status(subscription)
    return CustomerSubscriptionRead(
        id=subscription.id,
        customer_account_id=subscription.customer_account_id,
        package_plan_id=subscription.package_plan_id,
        package_price_id=subscription.package_price_id,
        status=subscription.status,
        access_source=subscription.access_source,
        currency=subscription.currency,
        amount_minor=subscription.amount_minor,
        billing_interval=subscription.billing_interval,
        current_period_start=subscription.current_period_start,
        current_period_end=subscription.current_period_end,
        cancel_at_period_end=subscription.cancel_at_period_end,
        cancelled_at=subscription.cancelled_at,
        started_at=subscription.started_at,
        ended_at=subscription.ended_at,
        provider=subscription.provider,
        package_name=package.name if package else None,
        entitlement_summary=subscription_entitlement_summary(db, subscription),
        created_at=subscription.created_at,
        updated_at=subscription.updated_at,
        lifecycle_status=subscription_lifecycle_status(subscription),
        next_renewal_at=subscription.current_period_end if lifecycle_status in {"ACTIVE", "EXPIRING_SOON"} else None,
    )


@router.post("/checkout", response_model=CheckoutRead)
def start_checkout(request: Request, payload: CheckoutCreate, current_user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    request_id = getattr(request.state, "request_id", "unknown")
    logger.info("billing_checkout_started request_id=%s package_price_id=%s", request_id, payload.package_price_id)
    try:
        redirect_url = settings.auth_redirect_url(
            "/billing",
            request.headers.get("X-Ellenor-Frontend-Origin"),
            fallback_url=settings.checkout_redirect_url,
        )
        subscription, transaction = create_checkout(
            db,
            current_user=current_user,
            package_price_id=payload.package_price_id,
            customer_account_id=payload.customer_account_id,
            redirect_url=redirect_url,
        )
    except HTTPException as exc:
        logger.warning("billing_checkout_failed request_id=%s status=%s detail=%s", request_id, exc.status_code, exc.detail)
        raise
    except Exception:
        logger.exception("billing_checkout_failed request_id=%s", request_id)
        raise
    db.commit()
    db.refresh(subscription)
    db.refresh(transaction)
    return CheckoutRead(
        transaction_id=transaction.id,
        subscription_id=subscription.id,
        customer_account_id=subscription.customer_account_id,
        package_price_id=payload.package_price_id,
        amount_minor=transaction.amount_minor,
        currency=transaction.currency,
        billing_interval=subscription.billing_interval,
        provider=transaction.provider,
        provider_reference=transaction.provider_reference,
        checkout_url=transaction.checkout_url or "",
        status=transaction.status,
    )


@router.post("/subscription/renew", response_model=CheckoutRead)
def start_renewal(request: Request, payload: RenewalCreate, current_user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    redirect_url = settings.auth_redirect_url(
        "/billing",
        request.headers.get("X-Ellenor-Frontend-Origin"),
        fallback_url=settings.checkout_redirect_url,
    )
    subscription, transaction = create_renewal_checkout(
        db,
        current_user=current_user,
        subscription_id=payload.subscription_id,
        package_price_id=payload.package_price_id,
        redirect_url=redirect_url,
    )
    db.commit()
    db.refresh(subscription)
    db.refresh(transaction)
    return CheckoutRead(
        transaction_id=transaction.id,
        subscription_id=subscription.id,
        customer_account_id=subscription.customer_account_id,
        package_price_id=transaction.package_price_id,
        amount_minor=transaction.amount_minor,
        currency=transaction.currency,
        billing_interval=subscription.billing_interval,
        provider=transaction.provider,
        provider_reference=transaction.provider_reference,
        checkout_url=transaction.checkout_url or "",
        status=transaction.status,
    )


@router.get("/checkout/status", response_model=CheckoutStatusRead)
def get_checkout_status(
    provider: str,
    reference: str,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    account_ids = [account.id for account, _membership in list_user_account_memberships(db, current_user.id)]
    transaction = (
        db.query(PaymentTransaction)
        .filter(
            PaymentTransaction.customer_account_id.in_(account_ids),
            PaymentTransaction.provider == provider.lower(),
            PaymentTransaction.provider_reference == reference,
        )
        .first()
    )
    if not transaction:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Checkout was not found for this account")
    subscription = (
        db.query(CustomerSubscription)
        .filter(CustomerSubscription.id == transaction.subscription_id)
        .first()
        if transaction.subscription_id
        else None
    )
    verified = transaction.status == "SUCCESSFUL" and bool(transaction.provider_transaction_id) and bool(subscription and subscription.status == "ACTIVE")
    if verified:
        message = "Payment confirmed. Your Ellenor Events access is active."
    elif transaction.status in {"FAILED", "CANCELLED", "REFUNDED"}:
        message = "The payment was not completed. Your account has not received paid access."
    else:
        message = "Payment is still being verified. Your package will activate after the provider confirms it."
    return CheckoutStatusRead(
        transaction_id=transaction.id,
        subscription_id=transaction.subscription_id,
        provider=transaction.provider,
        provider_reference=transaction.provider_reference,
        payment_status=transaction.status,
        subscription_status=subscription.status if subscription else None,
        lifecycle_status=subscription_lifecycle_status(subscription) if subscription else None,
        verified=verified,
        message=message,
    )


@router.get("/subscription", response_model=BillingOverview)
def get_billing_overview(current_user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    account_ids = [account.id for account, _membership in list_user_account_memberships(db, current_user.id)]
    subscriptions = list_account_subscriptions(db, account_ids)
    payments = list_account_payments(db, account_ids)
    reminders = [
        SubscriptionReminderRead.model_validate(reminder)
        for reminder in db.query(SubscriptionReminder)
        .filter(SubscriptionReminder.customer_account_id.in_(account_ids))
        .order_by(SubscriptionReminder.created_at.desc())
        .limit(20)
        .all()
    ]
    return BillingOverview(
        subscriptions=[serialize_subscription(subscription, db) for subscription in subscriptions],
        payments=[serialize_payment(payment) for payment in payments],
        reminders=reminders,
        billing_mode=settings.billing_mode,
        billing_enabled=settings.billing_enabled,
        access_mode="EARLY_ACCESS" if settings.billing_mode == "disabled" and any(active_entitlements(db, account_id, EARLY_ACCESS_ENTITLEMENT_KEY) for account_id in account_ids) else None,
    )


@router.post("/subscription/cancel", response_model=CustomerSubscriptionRead)
def cancel_customer_subscription(payload: SubscriptionCancelRequest, current_user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    subscription = db.query(CustomerSubscription).filter(CustomerSubscription.id == payload.subscription_id).first()
    if not subscription:
        from fastapi import HTTPException, status

        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Subscription not found")
    require_account_owner(db, subscription.customer_account_id, current_user.id)
    cancel_subscription(db, subscription, cancel_at_period_end=payload.cancel_at_period_end)
    db.commit()
    db.refresh(subscription)
    return serialize_subscription(subscription, db)


@router.post("/access-tokens/redeem", response_model=CustomerSubscriptionRead)
def redeem_access_token(payload: MarketingAccessTokenRedeem, current_user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    subscription = redeem_marketing_access_token(db, current_user=current_user, code=payload.code, customer_account_id=payload.customer_account_id)
    db.commit()
    db.refresh(subscription)
    return serialize_subscription(subscription, db)


@router.post("/maintenance/expire")
def run_subscription_maintenance(request: Request, db: Session = Depends(get_db)):
    expected = settings.cron_secret
    authorization = request.headers.get("authorization", "")
    if not expected:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Subscription maintenance is not configured")
    if not hmac.compare_digest(authorization, f"Bearer {expected}"):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Subscription maintenance authorization failed")
    expired_ids = expire_due_subscriptions(db)
    reminders = create_due_subscription_reminders(db)
    db.commit()
    return {"status": "processed", "expired_subscription_ids": [str(item) for item in expired_ids], "reminders_created": len(reminders)}


@router.post("/webhooks/flutterwave", response_model=FlutterwaveWebhookRead)
async def flutterwave_webhook(request: Request, db: Session = Depends(get_db)):
    raw_body = await request.body()
    import json

    payload = json.loads(raw_body)
    provider = get_payment_provider("mock" if get_payment_provider().name == "mock" else "flutterwave")
    event, transaction, subscription = process_provider_webhook(db, provider=provider, headers=dict(request.headers), payload=payload, raw_body=raw_body)
    db.commit()
    return FlutterwaveWebhookRead(
        status=event.status,
        event_id=event.id,
        transaction_id=transaction.id if transaction else None,
        subscription_id=subscription.id if subscription else None,
    )


@router.post("/webhooks/morzepay", response_model=FlutterwaveWebhookRead)
async def morzepay_webhook(request: Request, db: Session = Depends(get_db)):
    raw_body = await request.body()
    import json

    payload = json.loads(raw_body)
    provider = get_payment_provider("morzepay")
    event, transaction, subscription = process_provider_webhook(db, provider=provider, headers=dict(request.headers), payload=payload, raw_body=raw_body)
    db.commit()
    return FlutterwaveWebhookRead(
        status=event.status,
        event_id=event.id,
        transaction_id=transaction.id if transaction else None,
        subscription_id=subscription.id if subscription else None,
    )
