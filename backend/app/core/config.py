from functools import lru_cache
from urllib.parse import urlsplit

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Ellenor Events Coordination System"
    environment: str = "development"
    database_url: str | None = None
    database_pooler_url: str | None = None
    postgres_url: str | None = None
    postgres_prisma_url: str | None = None
    postgres_url_non_pooling: str | None = None
    supabase_db_url: str | None = None
    auth_provider: str = "supabase"
    supabase_url: str | None = None
    supabase_anon_key: str | None = None
    next_public_supabase_url: str | None = None
    next_public_supabase_anon_key: str | None = None
    supabase_service_role_key: str | None = None
    supabase_jwt_secret: str | None = None
    jwt_secret: str = "development-only-change-me"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 1440
    otp_expire_minutes: int = 10
    otp_rate_limit_window_minutes: int = 15
    otp_rate_limit_max_attempts: int = 5
    development_otp_code: str = "000000"
    allow_dev_auth_headers: bool = False
    frontend_url: str = "http://localhost:3000"
    production_frontend_url: str = "https://ellenor-events.vercel.app"
    vercel_env: str | None = None
    vercel: str | None = None
    vercel_url: str | None = None
    auth_confirmation_redirect_url: str | None = None
    auth_allowed_redirect_origins: str | None = None
    cors_origins: str | None = None
    whatsapp_mode: str = "manual_links"
    email_provider: str = "resend"
    resend_api_key: str | None = None
    resend_from_email: str = "Ellenor Events <noreply@ellenor.events>"
    resend_api_base_url: str = "https://api.resend.com"
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_username: str | None = None
    smtp_password: str | None = None
    smtp_use_tls: bool = True
    email_from_name: str = "Ellenor Events"
    email_from_address: str | None = None
    email_delivery_timeout_seconds: float = 15
    whatsapp_cloud_api_token: str | None = None
    whatsapp_phone_number_id: str | None = None
    notification_max_attempts: int = 3
    payment_provider: str = "flutterwave"
    flutterwave_secret_key: str | None = None
    flutterwave_public_key: str | None = None
    flutterwave_webhook_secret: str | None = None
    flutterwave_base_url: str = "https://api.flutterwave.com/v3"
    morzepay_api_key: str | None = None
    morzepay_webhook_secret: str | None = None
    morzepay_base_url: str = "https://morzepay.com/v1"
    billing_checkout_redirect_url: str | None = None
    billing_grace_period_days: int = 7
    cron_secret: str | None = None
    document_storage_bucket: str = "event-documents"
    document_max_file_size_bytes: int = 10485760
    document_signed_url_expire_seconds: int = 300

    model_config = SettingsConfigDict(
        env_file=("backend/.env", ".env", "backend/.env.local", ".env.local", "../.env.local"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def allowed_cors_origins(self) -> list[str]:
        origins = [self.frontend_url]
        if self.cors_origins:
            origins.extend(origin.strip() for origin in self.cors_origins.split(",") if origin.strip())
        return list(dict.fromkeys(origins))

    @staticmethod
    def normalize_origin(value: str | None) -> str | None:
        if not value:
            return None
        parsed = urlsplit(value.strip())
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            return None
        if parsed.path not in {"", "/"} or parsed.query or parsed.fragment or parsed.username or parsed.password:
            return None
        return f"{parsed.scheme.lower()}://{parsed.netloc.lower()}"

    @property
    def allowed_auth_redirect_origins(self) -> list[str]:
        candidates = [self.frontend_url, self.production_frontend_url, self.auth_confirmation_redirect_url]
        if self.auth_allowed_redirect_origins:
            candidates.extend(self.auth_allowed_redirect_origins.split(","))
        origins = [self.normalize_origin(candidate) for candidate in candidates]
        return list(dict.fromkeys(origin for origin in origins if origin))

    def auth_redirect_url(self, route: str, request_origin: str | None = None, fallback_url: str | None = None) -> str:
        origin = self.normalize_origin(request_origin)
        if origin in self.allowed_auth_redirect_origins:
            return f"{origin}{route}"
        fallback = fallback_url or f"{self.frontend_url.rstrip('/')}{route}"
        fallback_parts = urlsplit(fallback)
        fallback_origin = self.normalize_origin(f"{fallback_parts.scheme}://{fallback_parts.netloc}")
        if self.is_deployed_production and fallback_origin and fallback_origin.startswith(("http://localhost", "http://127.0.0.1")):
            return f"{self.production_frontend_url.rstrip('/')}{route}"
        if not fallback_origin or fallback_origin not in self.allowed_auth_redirect_origins:
            raise RuntimeError("Auth redirect URL is not configured with an allowed frontend origin")
        return fallback

    @property
    def uses_remote_supabase_auth(self) -> bool:
        return self.auth_provider == "supabase" and bool(self.resolved_supabase_url and self.resolved_supabase_anon_key)

    @property
    def has_configured_database_url(self) -> bool:
        return bool(self.configured_database_url)

    @property
    def configured_database_url(self) -> str | None:
        return (
            self.database_pooler_url
            or self.database_url
            or self.postgres_prisma_url
            or self.postgres_url
            or self.postgres_url_non_pooling
            or self.supabase_db_url
        )

    @property
    def resolved_supabase_url(self) -> str | None:
        return self.supabase_url or self.next_public_supabase_url

    @property
    def resolved_supabase_anon_key(self) -> str | None:
        return self.supabase_anon_key or self.next_public_supabase_anon_key

    @property
    def jwt_signing_secret(self) -> str:
        return self.supabase_jwt_secret or self.jwt_secret

    @property
    def sqlalchemy_database_url(self) -> str:
        url = self.configured_database_url
        if not url:
            raise RuntimeError(
                "Database URL is not configured. Set DATABASE_POOLER_URL, DATABASE_URL, "
                "POSTGRES_PRISMA_URL, POSTGRES_URL, POSTGRES_URL_NON_POOLING, or SUPABASE_DB_URL."
            )
        if "localhost" in url or "127.0.0.1" in url:
            raise RuntimeError(
                "Localhost database URLs are not allowed for this deployment. "
                "Set DATABASE_POOLER_URL or DATABASE_URL to the Supabase/Postgres database."
            )
        return self.normalize_database_url(url)

    @staticmethod
    def normalize_database_url(url: str) -> str:
        if url.startswith("postgres://"):
            return url.replace("postgres://", "postgresql+psycopg://", 1)
        if url.startswith("postgresql://"):
            return url.replace("postgresql://", "postgresql+psycopg://", 1)
        return url

    @property
    def safe_database_host(self) -> str | None:
        url = self.configured_database_url
        if not url:
            return None
        try:
            from urllib.parse import urlparse

            parsed = urlparse(self.normalize_database_url(url))
            return parsed.hostname
        except ValueError:
            return "invalid"

    @property
    def database_points_to_localhost(self) -> bool:
        host = self.safe_database_host
        return host in {"localhost", "127.0.0.1", "::1"}

    def validate_deployment_configuration(self) -> None:
        errors = []
        if not self.has_configured_database_url:
            errors.append("database URL is missing")
        elif self.database_points_to_localhost:
            errors.append("database URL points to localhost")
        if self.auth_provider == "supabase" and not self.resolved_supabase_url:
            errors.append("Supabase URL is missing")
        if self.auth_provider == "supabase" and not self.resolved_supabase_anon_key:
            errors.append("Supabase anon key is missing")
        if self.is_production and self.frontend_url.startswith(("http://localhost", "http://127.0.0.1")):
            errors.append("frontend URL points to localhost")
        if self.is_production and any(
            origin.startswith(("http://localhost", "http://127.0.0.1"))
            for origin in (self.frontend_url, self.auth_confirmation_redirect_url)
            if origin
        ):
            errors.append("auth redirect origins include localhost")
        if self.is_production and self.payment_provider == "mock":
            errors.append("mock payment provider is not allowed in production")
        if self.is_production and not self.cron_secret:
            errors.append("subscription maintenance secret is missing")
        if self.payment_provider not in {"mock", "flutterwave", "morzepay"}:
            errors.append("payment provider is unsupported")
        if self.is_production and self.payment_provider == "flutterwave":
            if not self.flutterwave_secret_key:
                errors.append("flutterwave_secret_key_missing")
            if not self.flutterwave_webhook_secret:
                errors.append("flutterwave_webhook_secret_missing")
        if self.is_production and self.payment_provider == "morzepay":
            if not self.morzepay_api_key:
                errors.append("Morzepay API key is missing")
            if not self.morzepay_webhook_secret:
                errors.append("Morzepay webhook secret is missing")
        if self.is_production and self.email_provider == "mock":
            errors.append("mock email provider is not allowed in production")
        if self.is_production and self.email_provider == "resend" and not self.resend_api_key:
            errors.append("Resend email provider key is missing")
        if self.email_provider not in {"mock", "resend", "gmail"}:
            errors.append("email provider is unsupported")
        if self.is_production and self.email_provider == "gmail":
            if not self.smtp_username:
                errors.append("SMTP username is missing")
            if not self.smtp_password:
                errors.append("SMTP password is missing")
            if not (self.email_from_address or self.smtp_username):
                errors.append("email sender address is missing")
        if errors:
            raise RuntimeError(
                "Invalid deployment configuration: "
                + "; ".join(errors)
                + ". Configure the backend service environment variables in Vercel."
            )

    @property
    def deployment_config_errors(self) -> list[str]:
        errors = []
        if not self.has_configured_database_url:
            errors.append("database_url_missing")
        elif self.database_points_to_localhost:
            errors.append("database_url_points_to_localhost")
        if self.auth_provider == "supabase" and not self.resolved_supabase_url:
            errors.append("supabase_url_missing")
        if self.auth_provider == "supabase" and not self.resolved_supabase_anon_key:
            errors.append("supabase_anon_key_missing")
        if self.is_production and self.frontend_url.startswith(("http://localhost", "http://127.0.0.1")):
            errors.append("frontend_url_points_to_localhost")
        if self.is_production and any(
            origin.startswith(("http://localhost", "http://127.0.0.1"))
            for origin in (self.frontend_url, self.auth_confirmation_redirect_url)
            if origin
        ):
            errors.append("auth_redirect_origins_include_localhost")
        if self.is_production and self.payment_provider == "mock":
            errors.append("mock_payment_provider_in_production")
        if self.is_production and not self.cron_secret:
            errors.append("cron_secret_missing")
        if self.payment_provider not in {"mock", "flutterwave", "morzepay"}:
            errors.append("payment_provider_unsupported")
        if self.is_production and self.payment_provider == "flutterwave":
            if not self.flutterwave_secret_key:
                errors.append("flutterwave_secret_key_missing")
            if not self.flutterwave_webhook_secret:
                errors.append("flutterwave_webhook_secret_missing")
        if self.is_production and self.payment_provider == "morzepay":
            if not self.morzepay_api_key:
                errors.append("morzepay_api_key_missing")
            if not self.morzepay_webhook_secret:
                errors.append("morzepay_webhook_secret_missing")
        if self.is_production and self.email_provider == "mock":
            errors.append("mock_email_provider_in_production")
        if self.is_production and self.email_provider == "resend" and not self.resend_api_key:
            errors.append("resend_api_key_missing")
        if self.email_provider not in {"mock", "resend", "gmail"}:
            errors.append("email_provider_unsupported")
        if self.is_production and self.email_provider == "gmail":
            if not self.smtp_username:
                errors.append("smtp_username_missing")
            if not self.smtp_password:
                errors.append("smtp_password_missing")
            if not (self.email_from_address or self.smtp_username):
                errors.append("email_from_address_missing")
        return errors

    @property
    def is_production(self) -> bool:
        return self.environment.lower() in {"production", "prod"}

    @property
    def is_vercel_runtime(self) -> bool:
        return self.vercel == "1" or bool(self.vercel_env) or bool(self.vercel_url)

    @property
    def is_deployed_production(self) -> bool:
        return (
            self.is_production
            or (self.vercel_env or "").lower() == "production"
            or (self.is_vercel_runtime and self.frontend_url.startswith(("http://localhost", "http://127.0.0.1")))
        )

    @property
    def checkout_redirect_url(self) -> str:
        return self.billing_checkout_redirect_url or f"{self.frontend_url.rstrip('/')}/billing"

    @property
    def signup_confirmation_redirect_url(self) -> str:
        return self.auth_redirect_url("/login", fallback_url=self.auth_confirmation_redirect_url)


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
