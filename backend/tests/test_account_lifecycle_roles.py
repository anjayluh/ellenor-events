import httpx

from app.models.auth_challenge import AuthChallenge
from app.models.staff_member import StaffMember
from app.models.user import User
from app.schemas.auth import ConfirmationResendRequest
from app.services.auth_service import resend_signup_confirmation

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
