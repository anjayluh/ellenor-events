import httpx
import pytest
from fastapi import HTTPException
from uuid import uuid4

from app.models.auth_challenge import AuthChallenge
from app.models.staff_member import StaffMember
from app.models.user import User
from app.schemas.auth import ConfirmationResendRequest
from app.models.vendor_portal import VendorProfile
from app.core.config import settings
from app.services.auth_service import resend_signup_confirmation, upsert_public_user_from_supabase_auth

from conftest import auth_headers, create_project_with_member, create_user


def test_public_registration_creates_event_owner_or_service_provider_accounts(client):
    owner = client.post("/auth/register", json={"email": "owner@example.com", "password": "password123", "name": "Owner", "account_type": "EVENT_OWNER"})
    provider = client.post("/auth/register", json={"email": "provider@example.com", "password": "password123", "name": "Provider", "account_type": "SERVICE_PROVIDER"})

    assert owner.status_code == 200
    assert owner.json()["user"]["account_type"] == "EVENT_OWNER"
    assert provider.status_code == 200
    assert provider.json()["user"]["account_type"] == "SERVICE_PROVIDER"


def test_provider_cannot_create_event_or_use_customer_provider_routes(client, db_session):
    provider = create_user(db_session, email="provider@example.com")
    provider.account_type = "SERVICE_PROVIDER"
    db_session.commit()

    project = client.post("/projects", headers=auth_headers(provider), json={"type": "wedding", "title": "Not allowed", "event_date": None})
    profile = client.put("/vendors/portal/profile", headers=auth_headers(provider), json={"business_name": "Provider Studio", "category": "Photography"})

    assert project.status_code == 403
    assert profile.status_code == 200


def test_event_owner_cannot_use_provider_portal(client, db_session):
    owner = create_user(db_session, email="owner@example.com")
    response = client.get("/vendors/portal/profile", headers=auth_headers(owner))
    assert response.status_code == 403


def test_local_login_cannot_reactivate_deleted_or_pending_account(client, db_session):
    deleted = create_user(db_session, email="deleted-login@example.com")
    deleted.status = "DELETED"
    from datetime import datetime, timezone

    deleted.deleted_at = datetime.now(timezone.utc)
    pending = create_user(db_session, email="pending-login@example.com")
    pending.status = "DELETION_PENDING"
    db_session.commit()

    deleted_response = client.post("/auth/login", json={"email": deleted.email, "password": "password123"})
    pending_response = client.post("/auth/login", json={"email": pending.email, "password": "password123"})

    assert deleted_response.status_code == 403
    assert pending_response.status_code == 403


def test_provider_account_type_survives_profile_sync(db_session):
    provider_id = uuid4()

    auth_user = {
        "id": str(provider_id),
        "email": "provider-sync@example.com",
        "user_metadata": {"name": "Provider", "account_type": "SERVICE_PROVIDER"},
    }
    synced = upsert_public_user_from_supabase_auth(db_session, auth_user)
    assert synced.account_type == "SERVICE_PROVIDER"

    auth_user["user_metadata"]["account_type"] = "EVENT_OWNER"
    resynced = upsert_public_user_from_supabase_auth(db_session, auth_user)
    assert resynced.account_type == "SERVICE_PROVIDER"

    invalid = upsert_public_user_from_supabase_auth(
        db_session,
        {
            "id": str(uuid4()),
            "email": "invalid-role@example.com",
            "user_metadata": {"account_type": "SUPER_ADMIN"},
        },
    )
    assert invalid.account_type == "EVENT_OWNER"


def test_provider_cannot_reactivate_profile_through_self_service(client, db_session):
    for profile_status in ("suspended", "hidden"):
        provider = create_user(db_session, email=f"{profile_status}-provider@example.com")
        provider.account_type = "SERVICE_PROVIDER"
        db_session.add(VendorProfile(user_id=provider.id, business_name="Status Studio", category="Photography", status=profile_status))
        db_session.commit()

        response = client.put(
            "/vendors/portal/profile",
            headers=auth_headers(provider),
            json={"business_name": "Status Studio", "category": "Photography", "status": "active"},
        )

        assert response.status_code == 200
        assert response.json()["status"] == profile_status
        assert db_session.query(VendorProfile).filter(VendorProfile.user_id == provider.id).one().status == profile_status


def test_only_authorized_admin_can_change_provider_profile_status(client, db_session):
    admin = create_user(db_session, email="vendor-admin@example.com")
    db_session.add(StaffMember(user_id=admin.id, role="SUPER_ADMIN", status="active", permissions_json={"permissions": []}))
    provider = create_user(db_session, email="status-provider@example.com")
    provider.account_type = "SERVICE_PROVIDER"
    db_session.add(VendorProfile(user_id=provider.id, business_name="Status Studio", category="Decor"))
    db_session.commit()

    denied = client.patch(
        f"/admin/vendor-profiles/{provider.id}/status",
        headers=auth_headers(provider),
        json={"status": "suspended"},
    )
    changed = client.patch(
        f"/admin/vendor-profiles/{provider.id}/status",
        headers=auth_headers(admin),
        json={"status": "suspended"},
    )

    assert denied.status_code == 403
    assert changed.status_code == 200
    assert changed.json()["status"] == "suspended"


def test_non_super_admin_cannot_grant_super_admin_access(client, db_session):
    operator = create_user(db_session, email="operator@example.com")
    db_session.add(StaffMember(user_id=operator.id, role="PLATFORM_ADMIN", status="active", permissions_json={"permissions": ["admin.permissions.manage"]}))
    db_session.commit()

    response = client.post(
        "/admin/staff",
        headers=auth_headers(operator),
        json={"email": "new-super@example.com", "role": "SUPER_ADMIN", "permissions": [], "status": "active"},
    )

    assert response.status_code == 403
    assert db_session.query(StaffMember).filter(StaffMember.role == "SUPER_ADMIN", StaffMember.user_id != operator.id).count() == 0


def test_pending_account_deletion_can_be_retried_by_admin(client, db_session, monkeypatch):
    admin = create_user(db_session, email="deletion-admin@example.com")
    db_session.add(StaffMember(user_id=admin.id, role="SUPER_ADMIN", status="active", permissions_json={"permissions": []}))
    target = create_user(db_session, email="pending-delete@example.com")
    target.status = "DELETION_PENDING"
    db_session.commit()
    monkeypatch.setattr(settings, "auth_provider", "supabase")
    monkeypatch.setattr(settings, "supabase_url", "https://test.example.com")
    monkeypatch.setattr(settings, "supabase_anon_key", "test-key")
    monkeypatch.setattr("app.api.dependencies.decode_supabase_access_token", lambda token: (admin.id, {}))
    monkeypatch.setattr("app.api.admin.delete_supabase_auth_user", lambda user_id, missing_ok=False: None)

    response = client.post(f"/admin/users/{target.id}/deletion-retry", headers=auth_headers(admin))

    assert response.status_code == 200
    assert response.json()["status"] == "DELETED"
    assert db_session.get(User, target.id).deleted_at is not None


def test_failed_pending_account_deletion_remains_blocked(client, db_session, monkeypatch):
    admin = create_user(db_session, email="deletion-failure-admin@example.com")
    db_session.add(StaffMember(user_id=admin.id, role="SUPER_ADMIN", status="active", permissions_json={"permissions": []}))
    target = create_user(db_session, email="pending-failure@example.com")
    target.status = "DELETION_PENDING"
    db_session.commit()
    monkeypatch.setattr(settings, "auth_provider", "supabase")
    monkeypatch.setattr(settings, "supabase_url", "https://test.example.com")
    monkeypatch.setattr(settings, "supabase_anon_key", "test-key")
    monkeypatch.setattr("app.api.dependencies.decode_supabase_access_token", lambda token: (admin.id, {}))

    def fail_delete(user_id, missing_ok=False):
        raise HTTPException(status_code=502, detail="Auth unavailable")

    monkeypatch.setattr("app.api.admin.delete_supabase_auth_user", fail_delete)
    response = client.post(f"/admin/users/{target.id}/deletion-retry", headers=auth_headers(admin))

    assert response.status_code == 502
    assert db_session.get(User, target.id).status == "DELETION_PENDING"


def test_admin_can_suspend_and_restore_event_owner(client, db_session):
    admin = create_user(db_session, email="admin@example.com")
    db_session.add(StaffMember(user_id=admin.id, role="SUPER_ADMIN", status="active", permissions_json={"permissions": []}))
    target = create_user(db_session, email="target@example.com")
    db_session.commit()

    suspended = client.patch(f"/admin/users/{target.id}/status", headers=auth_headers(admin), json={"status": "SUSPENDED"})
    assert suspended.status_code == 200
    assert suspended.json()["status"] == "SUSPENDED"

    blocked = client.get("/projects", headers=auth_headers(target))
    assert blocked.status_code == 403

    restored = client.patch(f"/admin/users/{target.id}/status", headers=auth_headers(admin), json={"status": "ACTIVE"})
    assert restored.status_code == 200
    assert restored.json()["status"] == "ACTIVE"


def test_user_deletion_preserves_project_record_but_blocks_account(client, db_session):
    owner = create_user(db_session, email="delete-me@example.com")
    project = create_project_with_member(db_session, owner)
    db_session.commit()

    deleted = client.delete("/auth/me", headers=auth_headers(owner))
    assert deleted.status_code == 200
    assert db_session.query(User).filter(User.id == owner.id).one().status == "DELETED"
    assert db_session.query(User).filter(User.id == owner.id).one().email.startswith("deleted-")
    assert db_session.get(type(project), project.id) is not None

    blocked = client.get("/projects", headers=auth_headers(owner))
    assert blocked.status_code == 403


def test_confirmation_resend_uses_safe_origin_and_records_rate_limit(db_session, monkeypatch):
    from app.core.config import settings

    monkeypatch.setattr(settings, "supabase_url", "https://example.supabase.co")
    monkeypatch.setattr(settings, "supabase_anon_key", "anon-key")
    monkeypatch.setattr(settings, "frontend_url", "https://ellenor-events.vercel.app")
    monkeypatch.setattr(settings, "auth_allowed_redirect_origins", "http://localhost:3000,https://ellenor-events.vercel.app")
    captured = {"url": ""}

    def post(url, **kwargs):
        captured["url"] = url
        return httpx.Response(200, json={}, request=httpx.Request("POST", url))

    monkeypatch.setattr("app.services.auth_service.httpx.post", post)
    resend_signup_confirmation(db_session, ConfirmationResendRequest(email="person@example.com"), request_origin="http://localhost:3000")
    db_session.commit()

    assert "redirect_to=http%3A%2F%2Flocalhost%3A3000%2Flogin" in captured["url"]
    challenge = db_session.query(AuthChallenge).one()
    assert challenge.purpose == "signup_confirmation"


def test_confirmation_resend_explains_when_account_is_already_confirmed(db_session, monkeypatch):
    from app.core.config import settings

    user = create_user(db_session, email="confirmed@example.com")
    monkeypatch.setattr(settings, "supabase_url", "https://example.supabase.co")
    monkeypatch.setattr(settings, "supabase_anon_key", "anon-key")
    monkeypatch.setattr(settings, "supabase_service_role_key", "service-role-key")
    monkeypatch.setattr(
        "app.services.auth_service.lookup_supabase_auth_user",
        lambda user_id: {"id": user_id, "email_confirmed_at": "2026-12-02T10:35:16Z"},
    )

    with pytest.raises(HTTPException) as exc_info:
        resend_signup_confirmation(db_session, ConfirmationResendRequest(email="confirmed@example.com"))

    assert exc_info.value.status_code == 409
    assert exc_info.value.detail == "This Ellenor Events account is already confirmed. Please sign in instead."


def test_confirmation_resend_checks_supabase_when_local_profile_is_missing(db_session, monkeypatch):
    from app.core.config import settings

    monkeypatch.setattr(settings, "supabase_url", "https://example.supabase.co")
    monkeypatch.setattr(settings, "supabase_anon_key", "anon-key")
    monkeypatch.setattr(settings, "supabase_service_role_key", "service-role-key")
    monkeypatch.setattr(
        "app.services.auth_service.lookup_supabase_auth_user_by_email",
        lambda email: {"email": email, "email_confirmed_at": "2026-12-02T10:35:16Z"},
    )

    with pytest.raises(HTTPException) as exc_info:
        resend_signup_confirmation(db_session, ConfirmationResendRequest(email="confirmed@example.com"))

    assert exc_info.value.status_code == 409
    assert exc_info.value.detail == "This Ellenor Events account is already confirmed. Please sign in instead."


def test_confirmation_resend_checks_auth_schema_when_admin_key_is_unavailable(db_session, monkeypatch):
    monkeypatch.setattr("app.services.auth_service.lookup_supabase_auth_user_by_email", lambda email: None)
    monkeypatch.setattr(
        "app.services.auth_service.lookup_auth_user_from_database",
        lambda db, email: {"email": email, "email_confirmed_at": "2026-12-02T10:35:16Z"},
    )

    with pytest.raises(HTTPException) as exc_info:
        resend_signup_confirmation(db_session, ConfirmationResendRequest(email="confirmed@example.com"))

    assert exc_info.value.status_code == 409
    assert exc_info.value.detail == "This Ellenor Events account is already confirmed. Please sign in instead."
