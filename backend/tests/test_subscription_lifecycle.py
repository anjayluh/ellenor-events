from datetime import datetime, timedelta, timezone

import pytest

from app.core.config import settings
from app.models import AccountEntitlement, CustomerSubscription, PaymentTransaction
from app.services.subscription_service import add_calendar_months, expire_due_subscriptions, subscription_lifecycle_status

from conftest import auth_headers, create_project_with_member, create_user
from test_billing_phase3 import seed_billing_catalog


def test_monthly_periods_use_calendar_months():
    january_end = datetime(2026, 1, 31, 12, tzinfo=timezone.utc)
    february_end = add_calendar_months(january_end)

    assert february_end == datetime(2026, 2, 28, 12, tzinfo=timezone.utc)


def test_lifecycle_status_distinguishes_expiring_and_expired(db_session):
    now = datetime.now(timezone.utc)
    subscription = CustomerSubscription(status="ACTIVE", current_period_end=now + timedelta(days=2))

    assert subscription_lifecycle_status(subscription, now=now) == "EXPIRING_SOON"
    subscription.current_period_end = now - timedelta(minutes=1)
    assert subscription_lifecycle_status(subscription, now=now) == "EXPIRED"


def test_expiry_revokes_paid_entitlements_idempotently(db_session):
    owner = create_user(db_session, name="Expiry Owner")
    project = create_project_with_member(db_session, owner)
    package, price = seed_billing_catalog(db_session)
    subscription = CustomerSubscription(
        customer_account_id=project.customer_account_id,
        package_plan_id=package.id,
        package_price_id=price.id,
        status="ACTIVE",
        access_source="PAID",
        currency="UGX",
        amount_minor=30000,
        billing_interval="MONTHLY",
        current_period_end=datetime.now(timezone.utc) - timedelta(days=1),
    )
    db_session.add(subscription)
    db_session.flush()
    entitlement = AccountEntitlement(
        customer_account_id=project.customer_account_id,
        key="events",
        quantity=1,
        metadata_json={"source": "PAID", "subscription_id": str(subscription.id)},
    )
    db_session.add(entitlement)
    db_session.commit()

    first = expire_due_subscriptions(db_session)
    second = expire_due_subscriptions(db_session)

    assert first == [subscription.id]
    assert second == []
    assert subscription.status == "EXPIRED"
    assert entitlement.status == "INACTIVE"


@pytest.fixture(autouse=True)
def mock_provider(monkeypatch):
    monkeypatch.setattr(settings, "payment_provider", "mock")


def test_renewal_reuses_subscription_and_blocks_duplicate_pending_payment(client, db_session):
    owner = create_user(db_session, name="Renewal Owner")
    project = create_project_with_member(db_session, owner)
    package, price = seed_billing_catalog(db_session)
    subscription = CustomerSubscription(
        customer_account_id=project.customer_account_id,
        package_plan_id=package.id,
        package_price_id=price.id,
        status="EXPIRED",
        access_source="PAID",
        currency="UGX",
        amount_minor=30000,
        billing_interval="MONTHLY",
        current_period_end=datetime.now(timezone.utc) - timedelta(days=1),
    )
    db_session.add(subscription)
    db_session.commit()

    response = client.post(
        "/billing/subscription/renew",
        headers=auth_headers(owner),
        json={"subscription_id": str(subscription.id), "package_price_id": str(price.id)},
    )
    duplicate = client.post(
        "/billing/subscription/renew",
        headers=auth_headers(owner),
        json={"subscription_id": str(subscription.id), "package_price_id": str(price.id)},
    )

    assert response.status_code == 200
    assert duplicate.status_code == 409
    assert db_session.query(CustomerSubscription).count() == 1
    assert db_session.query(PaymentTransaction).filter(PaymentTransaction.subscription_id == subscription.id).count() == 1


def test_expired_subscription_can_read_event_but_cannot_update_it(client, db_session):
    owner = create_user(db_session, name="Read Only Owner")
    project = create_project_with_member(db_session, owner)
    package, price = seed_billing_catalog(db_session)
    db_session.add(
        CustomerSubscription(
            customer_account_id=project.customer_account_id,
            package_plan_id=package.id,
            package_price_id=price.id,
            status="EXPIRED",
            access_source="PAID",
            currency="UGX",
            amount_minor=30000,
            billing_interval="MONTHLY",
            current_period_end=datetime.now(timezone.utc) - timedelta(days=1),
        )
    )
    db_session.commit()

    read_response = client.get(f"/projects/{project.id}", headers=auth_headers(owner))
    update_response = client.patch(
        f"/projects/{project.id}",
        headers=auth_headers(owner),
        json={"title": "Should remain unchanged"},
    )

    assert read_response.status_code == 200
    assert update_response.status_code == 402
    assert update_response.json()["detail"]["code"] == "SUBSCRIPTION_READ_ONLY"
