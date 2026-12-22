import httpx
import pytest
from fastapi import HTTPException
from starlette.requests import Request
from uuid import UUID

from app.api.auth import request_origin
from app.schemas.auth import LoginRequest, PasswordResetRequest, RegisterRequest
from app.services.auth_service import login_with_supabase_password, refresh_supabase_session, register_with_supabase_password, request_supabase_password_reset


@pytest.mark.parametrize(("provider_status", "code", "expected_status"), [
    (400, "invalid_credentials", 401),
    (400, "email_not_confirmed", 403),
    (429, "over_request_rate_limit", 429),
    (401, "invalid_api_key", 503),
    (500, "unexpected_failure", 503),
])
def test_password_login_distinguishes_account_errors_from_provider_failures(db_session, monkeypatch, provider_status, code, expected_status):
    request = httpx.Request("POST", "https://auth.example.org/token")
    response = httpx.Response(provider_status, json={"error_code": code}, request=request)
    monkeypatch.setattr("app.services.auth_service.supabase_auth_url", lambda _: str(request.url))
    monkeypatch.setattr("app.services.auth_service.supabase_auth_headers", lambda: {})
    monkeypatch.setattr("app.services.auth_service.httpx.post", lambda *args, **kwargs: response)

    with pytest.raises(HTTPException) as error:
        login_with_supabase_password(db_session, LoginRequest(email="qa@example.org", password="test-password"))

    assert error.value.status_code == expected_status


def test_request_origin_uses_forwarded_host_when_browser_origin_is_missing():
    request = Request(
        {
            "type": "http",
            "scheme": "https",
            "path": "/auth/register",
            "headers": [
                (b"host", b"backend.vercel.app"),
                (b"x-forwarded-host", b"ellenor-events.vercel.app"),
                (b"x-forwarded-proto", b"https"),
            ],
        }
    )

    assert request_origin(request) == "https://ellenor-events.vercel.app"


def test_request_origin_uses_vercel_deployment_signal_when_proxy_host_is_internal():
    request = Request(
        {
            "type": "http",
            "scheme": "http",
            "path": "/auth/register",
            "headers": [
                (b"host", b"127.0.0.1:3000"),
                (b"x-vercel-id", b"iad1::deployment-id"),
            ],
        }
    )

    assert request_origin(request) == "https://ellenor-events.vercel.app"


def test_request_origin_uses_explicit_browser_origin_header():
    request = Request(
        {
            "type": "http",
            "headers": [
                (b"host", b"backend.internal"),
                (b"x-ellenor-frontend-origin", b"http://localhost:3000"),
            ],
            "method": "POST",
            "path": "/auth/register",
            "scheme": "http",
            "server": ("backend.internal", 80),
            "client": ("127.0.0.1", 1234),
        }
    )

    assert request_origin(request) == "http://localhost:3000"


def test_request_origin_falls_back_to_production_for_remote_runtime_without_origin():
    request = Request(
        {
            "type": "http",
            "headers": [(b"host", b"backend.internal")],
            "method": "POST",
            "path": "/auth/register",
            "scheme": "http",
            "server": ("backend.internal", 80),
            "client": ("127.0.0.1", 1234),
        }
    )

    assert request_origin(request) == "https://ellenor-events.vercel.app"


class ErrorResponse:
    status_code = 400

    def __init__(self, payload: dict[str, str]):
        self.payload = payload

    def json(self):
        return self.payload


class RejectedResponse(ErrorResponse):
    def raise_for_status(self):
        raise httpx.HTTPStatusError("rejected", request=httpx.Request("POST", "https://example.com"), response=self)


class ServiceUnavailableResponse(RejectedResponse):
    status_code = 500


class ExistingAccountResponse:
    def json(self):
        return {
            "id": "4244a39f-8b81-4499-ba1f-946e10511290",
            "email": "person@example.com",
            "identities": [],
        }

    def raise_for_status(self):
        return None


class ExistingAccountResponseWithoutIdentityMetadata:
    def json(self):
        return {
            "id": "4244a39f-8b81-4499-ba1f-946e10511290",
            "email": "person@example.com",
        }

    def raise_for_status(self):
        return None


class ExistingAccountAdminResponse:
    status_code = 200

    def __init__(self, confirmed_at: str | None):
        self.confirmed_at = confirmed_at

    def raise_for_status(self):
        return None

    def json(self):
        return {"email_confirmed_at": self.confirmed_at}


class ExistingAccountAdminListResponse:
    status_code = 200

    def __init__(self, confirmed_at: str | None):
        self.confirmed_at = confirmed_at

    def raise_for_status(self):
        return None

    def json(self):
        return {
            "users": [
                {
                    "id": "2c823c7f-29ca-48e3-ae9c-8e933a596981",
                    "email": "person@example.com",
                    "email_confirmed_at": self.confirmed_at,
                }
            ]
        }


def test_refresh_supabase_session_rotates_tokens_and_preserves_user(db_session, monkeypatch):
    from app.core.config import settings
    from conftest import create_user

    user_id = UUID("4244a39f-8b81-4499-ba1f-946e10511290")
    user = create_user(db_session, email="person@example.com")
    user.id = user_id
    db_session.flush()
    monkeypatch.setattr(settings, "supabase_url", "https://example.supabase.co")
    monkeypatch.setattr(settings, "supabase_anon_key", "anon-key")
    monkeypatch.setattr(
        "app.services.auth_service.httpx.post",
        lambda *args, **kwargs: httpx.Response(
            200,
            json={
                "access_token": "rotated-access-token",
                "refresh_token": "rotated-refresh-token",
                "expires_in": 3600,
                "expires_at": 1900000000,
                "user": {"id": str(user_id), "email": "person@example.com", "user_metadata": {"name": "Person"}},
            },
            request=httpx.Request("POST", "https://example.supabase.co/auth/v1/token"),
        ),
    )

    session, local_user, auth_user = refresh_supabase_session(db_session, "old-refresh-token")

    assert session["access_token"] == "rotated-access-token"
    assert session["refresh_token"] == "rotated-refresh-token"
    assert local_user.id == user.id
    assert auth_user.email == "person@example.com"


def test_registration_detects_confirmed_obfuscated_account_without_service_role(db_session, monkeypatch):
    from app.core.config import settings

    responses = iter(
        [
            ExistingAccountResponse(),
            httpx.Response(200, json={"access_token": "supabase-token", "user": {"id": "4244a39f-8b81-4499-ba1f-946e10511290"}}),
        ]
    )
    monkeypatch.setattr(settings, "supabase_url", "https://example.supabase.co")
    monkeypatch.setattr(settings, "supabase_anon_key", "anon-key")
    monkeypatch.setattr(settings, "supabase_service_role_key", None)
    monkeypatch.setattr("app.services.auth_service.httpx.post", lambda *args, **kwargs: next(responses))

    with pytest.raises(HTTPException) as exc_info:
        register_with_supabase_password(
            db_session,
            RegisterRequest(email="person@example.com", password="password123", name="Person"),
        )

    assert exc_info.value.status_code == 409
    assert "confirmed Ellenor Events account" in exc_info.value.detail


def test_registration_detects_unconfirmed_obfuscated_account_without_service_role(db_session, monkeypatch):
    from app.core.config import settings

    responses = iter(
        [
            ExistingAccountResponse(),
            httpx.Response(400, json={"msg": "Email not confirmed"}),
        ]
    )
    monkeypatch.setattr(settings, "supabase_url", "https://example.supabase.co")
    monkeypatch.setattr(settings, "supabase_anon_key", "anon-key")
    monkeypatch.setattr(settings, "supabase_service_role_key", None)
    monkeypatch.setattr("app.services.auth_service.httpx.post", lambda *args, **kwargs: next(responses))

    with pytest.raises(HTTPException) as exc_info:
        register_with_supabase_password(
            db_session,
            RegisterRequest(email="person@example.com", password="password123", name="Person"),
        )

    assert exc_info.value.status_code == 403
    assert "still needs email confirmation" in exc_info.value.detail


def test_registration_does_not_claim_confirmation_for_unknown_existing_account(db_session, monkeypatch):
    from app.core.config import settings

    responses = iter(
        [
            ExistingAccountResponse(),
            httpx.Response(400, json={"msg": "Invalid login credentials"}),
        ]
    )
    monkeypatch.setattr(settings, "supabase_url", "https://example.supabase.co")
    monkeypatch.setattr(settings, "supabase_anon_key", "anon-key")
    monkeypatch.setattr(settings, "supabase_service_role_key", None)
    monkeypatch.setattr("app.services.auth_service.httpx.post", lambda *args, **kwargs: next(responses))

    with pytest.raises(HTTPException) as exc_info:
        register_with_supabase_password(
            db_session,
            RegisterRequest(email="person@example.com", password="password123", name="Person"),
        )

    assert exc_info.value.status_code == 409
    assert exc_info.value.detail == "An account already exists for this email. Please sign in instead."


@pytest.mark.parametrize(
    ("payload", "expected_status", "expected_detail"),
    [
        (
            {"msg": "User already registered"},
            409,
            "An account already exists for this email. Please sign in instead.",
        ),
        (
            {"msg": "Email not confirmed"},
            403,
            "This account is not confirmed. Check the email address used to sign up for the confirmation link, then return here to sign in.",
        ),
    ],
)
def test_registration_explains_existing_account_state(
    db_session,
    monkeypatch,
    payload: dict[str, str],
    expected_status: int,
    expected_detail: str,
):
    from app.core.config import settings

    monkeypatch.setattr(settings, "supabase_url", "https://example.supabase.co")
    monkeypatch.setattr(settings, "supabase_anon_key", "anon-key")
    monkeypatch.setattr(
        "app.services.auth_service.httpx.post",
        lambda *args, **kwargs: RejectedResponse(payload),
    )

    with pytest.raises(HTTPException) as exc_info:
        register_with_supabase_password(
            db_session,
            RegisterRequest(email="person@example.com", password="password123", name="Person"),
        )

    assert exc_info.value.status_code == expected_status
    assert exc_info.value.detail == expected_detail


def test_registration_explains_confirmation_service_failure(db_session, monkeypatch):
    from app.core.config import settings

    monkeypatch.setattr(settings, "supabase_url", "https://example.supabase.co")
    monkeypatch.setattr(settings, "supabase_anon_key", "anon-key")
    monkeypatch.setattr(
        "app.services.auth_service.httpx.post",
        lambda *args, **kwargs: ServiceUnavailableResponse({"msg": "Error sending confirmation email"}),
    )

    with pytest.raises(HTTPException) as exc_info:
        register_with_supabase_password(
            db_session,
            RegisterRequest(email="person@example.com", password="password123", name="Person"),
        )

    assert exc_info.value.status_code == 503
    assert "email confirmation could not be completed" in exc_info.value.detail


def test_registration_identifies_confirmed_supabase_obfuscated_existing_account(db_session, monkeypatch):
    from app.core.config import settings

    monkeypatch.setattr(settings, "supabase_url", "https://example.supabase.co")
    monkeypatch.setattr(settings, "supabase_anon_key", "anon-key")
    monkeypatch.setattr(settings, "supabase_service_role_key", "service-role-key")
    monkeypatch.setattr("app.services.auth_service.httpx.post", lambda *args, **kwargs: ExistingAccountResponse())
    monkeypatch.setattr("app.services.auth_service.httpx.get", lambda *args, **kwargs: ExistingAccountAdminListResponse("2026-08-26T10:46:04Z"))

    with pytest.raises(HTTPException) as exc_info:
        register_with_supabase_password(
            db_session,
            RegisterRequest(email="person@example.com", password="password123", name="Person"),
        )

    assert exc_info.value.status_code == 409
    assert exc_info.value.detail == "This email already has a confirmed Ellenor Events account. Please sign in instead."


def test_registration_explains_existing_unconfirmed_supabase_account(db_session, monkeypatch):
    from app.core.config import settings

    monkeypatch.setattr(settings, "supabase_url", "https://example.supabase.co")
    monkeypatch.setattr(settings, "supabase_anon_key", "anon-key")
    monkeypatch.setattr(settings, "supabase_service_role_key", "service-role-key")
    monkeypatch.setattr("app.services.auth_service.httpx.post", lambda *args, **kwargs: ExistingAccountResponse())
    monkeypatch.setattr("app.services.auth_service.httpx.get", lambda *args, **kwargs: ExistingAccountAdminListResponse(None))

    with pytest.raises(HTTPException) as exc_info:
        register_with_supabase_password(
            db_session,
            RegisterRequest(email="person@example.com", password="password123", name="Person"),
        )

    assert exc_info.value.status_code == 403
    assert "still needs email confirmation" in exc_info.value.detail


def test_registration_classifies_existing_account_without_identity_metadata(db_session, monkeypatch):
    from app.core.config import settings

    monkeypatch.setattr(settings, "supabase_url", "https://example.supabase.co")
    monkeypatch.setattr(settings, "supabase_anon_key", "anon-key")
    monkeypatch.setattr(settings, "supabase_service_role_key", "service-role-key")
    monkeypatch.setattr(
        "app.services.auth_service.httpx.post",
        lambda *args, **kwargs: ExistingAccountResponseWithoutIdentityMetadata(),
    )
    monkeypatch.setattr("app.services.auth_service.httpx.get", lambda *args, **kwargs: ExistingAccountAdminListResponse(None))

    with pytest.raises(HTTPException) as exc_info:
        register_with_supabase_password(
            db_session,
            RegisterRequest(email="person@example.com", password="password123", name="Person"),
        )

    assert exc_info.value.status_code == 403
    assert "still needs email confirmation" in exc_info.value.detail


def test_registration_uses_configured_frontend_confirmation_url(db_session, monkeypatch):
    from app.core.config import settings

    captured_urls: list[str] = []

    def post(*args, **kwargs):
        captured_urls.append(args[0])
        return RejectedResponse({"msg": "User already registered"})

    monkeypatch.setattr(settings, "supabase_url", "https://example.supabase.co")
    monkeypatch.setattr(settings, "supabase_anon_key", "anon-key")
    monkeypatch.setattr(settings, "frontend_url", "https://ellenor-events.vercel.app")
    monkeypatch.setattr(settings, "auth_confirmation_redirect_url", None)
    monkeypatch.setattr("app.services.auth_service.httpx.post", post)

    with pytest.raises(HTTPException):
        register_with_supabase_password(
            db_session,
            RegisterRequest(email="person@example.com", password="password123", name="Person"),
        )

    assert captured_urls[0] == "https://example.supabase.co/auth/v1/signup?redirect_to=https%3A%2F%2Fellenor-events.vercel.app%2Flogin"


def test_registration_uses_allowed_request_origin_for_local_development(db_session, monkeypatch):
    from app.core.config import settings

    captured_urls: list[str] = []

    def post(*args, **kwargs):
        captured_urls.append(args[0])
        return RejectedResponse({"msg": "User already registered"})

    monkeypatch.setattr(settings, "supabase_url", "https://example.supabase.co")
    monkeypatch.setattr(settings, "supabase_anon_key", "anon-key")
    monkeypatch.setattr(settings, "frontend_url", "https://ellenor-events.vercel.app")
    monkeypatch.setattr(settings, "auth_allowed_redirect_origins", "http://localhost:3000,https://ellenor-events.vercel.app")
    monkeypatch.setattr(settings, "auth_confirmation_redirect_url", None)
    monkeypatch.setattr("app.services.auth_service.httpx.post", post)

    with pytest.raises(HTTPException):
        register_with_supabase_password(
            db_session,
            RegisterRequest(email="person@example.com", password="password123", name="Person"),
            request_origin="http://localhost:3000",
        )

    assert "redirect_to=http%3A%2F%2Flocalhost%3A3000%2Flogin" in captured_urls[0]


def test_unapproved_registration_origin_uses_safe_fallback(db_session, monkeypatch):
    from app.core.config import settings

    captured_urls: list[str] = []

    def post(*args, **kwargs):
        captured_urls.append(args[0])
        return RejectedResponse({"msg": "User already registered"})

    monkeypatch.setattr(settings, "supabase_url", "https://example.supabase.co")
    monkeypatch.setattr(settings, "supabase_anon_key", "anon-key")
    monkeypatch.setattr(settings, "frontend_url", "https://ellenor-events.vercel.app")
    monkeypatch.setattr(settings, "auth_allowed_redirect_origins", "http://localhost:3000,https://ellenor-events.vercel.app")
    monkeypatch.setattr(settings, "auth_confirmation_redirect_url", None)
    monkeypatch.setattr("app.services.auth_service.httpx.post", post)

    with pytest.raises(HTTPException):
        register_with_supabase_password(
            db_session,
            RegisterRequest(email="person@example.com", password="password123", name="Person"),
            request_origin="https://untrusted.example",
        )

    assert "redirect_to=https%3A%2F%2Fellenor-events.vercel.app%2Flogin" in captured_urls[0]


def test_password_reset_uses_allowed_request_origin(monkeypatch):
    from app.core.config import settings

    captured_url = ""

    def post(*args, **kwargs):
        nonlocal captured_url
        captured_url = args[0]
        return httpx.Response(200, json={}, request=httpx.Request("POST", args[0]))

    monkeypatch.setattr(settings, "supabase_url", "https://example.supabase.co")
    monkeypatch.setattr(settings, "supabase_anon_key", "anon-key")
    monkeypatch.setattr(settings, "frontend_url", "https://ellenor-events.vercel.app")
    monkeypatch.setattr(settings, "auth_allowed_redirect_origins", "http://localhost:3000,https://ellenor-events.vercel.app")
    monkeypatch.setattr("app.services.auth_service.httpx.post", post)

    request_supabase_password_reset(
        PasswordResetRequest(email="person@example.com"),
        request_origin="http://localhost:3000",
    )

    assert "redirect_to=http%3A%2F%2Flocalhost%3A3000%2Freset-password" in captured_url


def test_password_reset_without_origin_uses_production_fallback(monkeypatch):
    from app.core.config import settings

    captured_url = ""

    def post(*args, **kwargs):
        nonlocal captured_url
        captured_url = args[0]
        return httpx.Response(200, json={}, request=httpx.Request("POST", args[0]))

    monkeypatch.setattr(settings, "supabase_url", "https://example.supabase.co")
    monkeypatch.setattr(settings, "supabase_anon_key", "anon-key")
    monkeypatch.setattr(settings, "frontend_url", "https://ellenor-events.vercel.app")
    monkeypatch.setattr(settings, "auth_allowed_redirect_origins", "http://localhost:3000,https://ellenor-events.vercel.app")
    monkeypatch.setattr("app.services.auth_service.httpx.post", post)

    request_supabase_password_reset(PasswordResetRequest(email="person@example.com"))

    assert "redirect_to=https%3A%2F%2Fellenor-events.vercel.app%2Freset-password" in captured_url


def test_password_reset_provider_failure_has_actionable_message(monkeypatch):
    from app.core.config import settings

    monkeypatch.setattr(settings, "supabase_url", "https://example.supabase.co")
    monkeypatch.setattr(settings, "supabase_anon_key", "anon-key")
    monkeypatch.setattr(
        "app.services.auth_service.httpx.post",
        lambda *args, **kwargs: ServiceUnavailableResponse({"error_code": "unexpected_failure"}),
    )

    with pytest.raises(HTTPException) as exc_info:
        request_supabase_password_reset(PasswordResetRequest(email="person@example.com"))

    assert exc_info.value.status_code == 503
    assert "Password reset emails are temporarily unavailable" in str(exc_info.value.detail)
