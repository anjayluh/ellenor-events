from datetime import timedelta
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.api.dependencies import get_current_user
from app.core.security import create_access_token, decode_access_token


def test_access_token_round_trip():
    user_id = uuid4()
    token = create_access_token(user_id)
    assert decode_access_token(token) == user_id


def test_access_token_rejects_invalid_token():
    with pytest.raises(ValueError):
        decode_access_token("not-a-real-token")


def test_access_token_rejects_expired_token():
    token = create_access_token(uuid4(), expires_delta=timedelta(minutes=-1))
    with pytest.raises(ValueError):
        decode_access_token(token)


def test_current_user_requires_token_when_dev_header_disabled():
    with pytest.raises(HTTPException) as exc_info:
        get_current_user(credentials=None, x_user_id=None, db=None)
    assert exc_info.value.status_code == 401


def test_allowed_cors_origins_deduplicates_frontend_and_extra_origins():
    from app.core.config import Settings

    settings = Settings(
        _env_file=None,
        frontend_url="https://ellenor-events.vercel.app",
        cors_origins="https://preview.vercel.app, https://ellenor-events.vercel.app",
    )

    assert settings.allowed_cors_origins == [
        "https://ellenor-events.vercel.app",
        "https://preview.vercel.app",
    ]


def test_vercel_runtime_uses_production_auth_fallback_when_frontend_default_is_local():
    from app.core.config import Settings

    settings = Settings(
        _env_file=None,
        environment="development",
        frontend_url="http://localhost:3000",
        production_frontend_url="https://ellenor-events.vercel.app",
        vercel="1",
    )

    assert settings.is_deployed_production is True
    assert settings.auth_redirect_url("/login") == "https://ellenor-events.vercel.app/login"


def test_postgresql_url_is_normalized_for_psycopg_driver():
    from app.core.config import Settings

    settings = Settings(
        _env_file=None,
        database_url="postgresql://postgres:postgres@db.example.supabase.co:5432/postgres",
        database_pooler_url=None,
    )

    assert settings.sqlalchemy_database_url == "postgresql+psycopg://postgres:postgres@db.example.supabase.co:5432/postgres"


def test_database_pooler_url_takes_precedence_over_vercel_aliases():
    from app.core.config import Settings

    settings = Settings(
        _env_file=None,
        database_pooler_url="postgresql://pooler:postgres@pooler.example.supabase.com:6543/postgres",
        postgres_url="postgres://direct:postgres@db.example.supabase.co:5432/postgres",
    )

    assert settings.sqlalchemy_database_url == "postgresql+psycopg://pooler:postgres@pooler.example.supabase.com:6543/postgres"


def test_vercel_postgres_aliases_are_supported_when_database_url_is_unset():
    from app.core.config import Settings

    settings = Settings(
        _env_file=None,
        database_url=None,
        database_pooler_url=None,
        postgres_prisma_url="postgres://prisma:postgres@db.example.supabase.co:5432/postgres",
    )

    assert settings.sqlalchemy_database_url == "postgresql+psycopg://prisma:postgres@db.example.supabase.co:5432/postgres"


def test_database_url_must_be_configured_explicitly():
    from app.core.config import Settings

    settings = Settings(_env_file=None, database_url=None, database_pooler_url=None)

    assert settings.has_configured_database_url is False
    with pytest.raises(RuntimeError, match="Database URL is not configured"):
        _ = settings.sqlalchemy_database_url


def test_localhost_database_url_is_rejected():
    from app.core.config import Settings

    settings = Settings(
        _env_file=None,
        database_url="postgresql://postgres:postgres@127.0.0.1:5432/ellenor_events",
        database_pooler_url=None,
    )

    assert "database_url_points_to_localhost" in settings.deployment_config_errors
    with pytest.raises(RuntimeError, match="Localhost database URLs are not allowed"):
        _ = settings.sqlalchemy_database_url


def test_remote_supabase_auth_requires_url_and_anon_key():
    from app.core.config import Settings

    disabled = Settings(_env_file=None, auth_provider="supabase", supabase_url="https://example.supabase.co")
    enabled = Settings(
        _env_file=None,
        auth_provider="supabase",
        supabase_url="https://example.supabase.co",
        supabase_anon_key="anon-key",
    )

    assert disabled.uses_remote_supabase_auth is False
    assert enabled.uses_remote_supabase_auth is True


def test_remote_supabase_auth_accepts_public_deployment_aliases():
    from app.core.config import Settings

    settings = Settings(
        _env_file=None,
        auth_provider="supabase",
        next_public_supabase_url="https://example.supabase.co",
        next_public_supabase_anon_key="anon-key",
    )

    assert settings.resolved_supabase_url == "https://example.supabase.co"
    assert settings.resolved_supabase_anon_key == "anon-key"
    assert settings.uses_remote_supabase_auth is True


def test_production_flutterwave_requires_server_credentials():
    from app.core.config import Settings

    settings = Settings(
        _env_file=None,
        environment="production",
        billing_mode="live",
        payment_provider="flutterwave",
        flutterwave_secret_key=None,
        flutterwave_webhook_secret=None,
    )

    assert "flutterwave_secret_key_missing" in settings.deployment_config_errors
    assert "flutterwave_webhook_secret_missing" in settings.deployment_config_errors


def test_production_frontend_url_cannot_point_to_localhost():
    from app.core.config import Settings

    settings = Settings(
        _env_file=None,
        environment="production",
        database_url="postgresql://postgres:postgres@db.example.supabase.co:5432/postgres",
        auth_provider="supabase",
        supabase_url="https://example.supabase.co",
        supabase_anon_key="anon-key",
        frontend_url="http://localhost:3000",
    )

    assert "frontend_url_points_to_localhost" in settings.deployment_config_errors


def test_production_gmail_requires_server_credentials():
    from app.core.config import Settings

    settings = Settings(
        _env_file=None,
        environment="production",
        database_url="postgresql://postgres:postgres@db.example.supabase.co:5432/postgres",
        auth_provider="supabase",
        supabase_url="https://example.supabase.co",
        supabase_anon_key="anon-key",
        frontend_url="https://ellenor-events.vercel.app",
        email_provider="gmail",
        smtp_username=None,
        smtp_password=None,
        email_from_address=None,
    )

    assert "smtp_username_missing" in settings.deployment_config_errors
    assert "smtp_password_missing" in settings.deployment_config_errors


def test_auth_redirect_origin_must_be_allowlisted():
    from app.core.config import Settings

    settings = Settings(
        _env_file=None,
        frontend_url="https://ellenor-events.vercel.app",
        auth_allowed_redirect_origins="http://localhost:3000",
    )

    assert settings.auth_redirect_url("/login", "http://localhost:3000") == "http://localhost:3000/login"
    assert settings.auth_redirect_url("/login", "https://untrusted.example") == "https://ellenor-events.vercel.app/login"


def test_canonical_production_origin_is_safe_when_only_local_origin_is_configured():
    from app.core.config import Settings

    settings = Settings(
        _env_file=None,
        frontend_url="http://localhost:3000",
        auth_allowed_redirect_origins="http://localhost:3000",
    )

    assert settings.auth_redirect_url("/login", "https://ellenor-events.vercel.app") == "https://ellenor-events.vercel.app/login"


def test_production_allows_local_origin_for_local_frontend_but_requires_remote_fallbacks():
    from app.core.config import Settings

    settings = Settings(
        _env_file=None,
        environment="production",
        database_url="postgresql://postgres:postgres@db.example.supabase.co:5432/postgres",
        auth_provider="supabase",
        supabase_url="https://example.supabase.co",
        supabase_anon_key="anon-key",
        frontend_url="https://ellenor-events.vercel.app",
        auth_allowed_redirect_origins="https://ellenor-events.vercel.app,http://localhost:3000",
    )

    assert "auth_redirect_origins_include_localhost" not in settings.deployment_config_errors


def test_vercel_production_never_falls_back_to_localhost_for_auth_links():
    from app.core.config import Settings

    settings = Settings(
        _env_file=None,
        vercel_env="production",
        frontend_url="http://localhost:3000",
        auth_confirmation_redirect_url="http://localhost:3000/login",
        auth_allowed_redirect_origins="http://localhost:3000",
    )

    assert settings.auth_redirect_url(
        "/login",
        fallback_url="http://localhost:3000/login",
    ) == "https://ellenor-events.vercel.app/login"
def test_local_auth_rejects_remote_database_bind():
    from types import SimpleNamespace

    import pytest
    from fastapi import HTTPException
    from sqlalchemy.engine import make_url

    from app.services.auth_service import require_local_auth_database

    remote = SimpleNamespace(get_bind=lambda: SimpleNamespace(url=make_url("postgresql://db.example.com/test")))
    with pytest.raises(HTTPException) as error:
        require_local_auth_database(remote)
    assert error.value.status_code == 503

    for address in ("sqlite:///:memory:", "postgresql://localhost/test", "postgresql:///test?host=/tmp"):
        local = SimpleNamespace(get_bind=lambda: SimpleNamespace(url=make_url(address)))
        require_local_auth_database(local)


def test_supabase_mode_rejects_local_tokens(monkeypatch):
    from types import SimpleNamespace
    from uuid import uuid4

    import pytest
    from fastapi import HTTPException

    from app.api.dependencies import get_current_user
    from app.core.config import settings
    from app.core.security import create_access_token

    token = create_access_token(uuid4())
    monkeypatch.setattr(settings, "auth_provider", "supabase")
    with pytest.raises(HTTPException) as error:
        get_current_user(credentials=SimpleNamespace(credentials=token), x_user_id=None, db=None)
    assert error.value.status_code == 401
