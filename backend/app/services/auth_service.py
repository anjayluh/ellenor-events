from datetime import datetime, timezone
from hashlib import sha256
from hmac import new as hmac_new
import logging
from urllib.parse import quote
from uuid import UUID

import httpx
from fastapi import HTTPException, status
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.auth_challenge import AuthChallenge
from app.models.vendor_portal import VendorProfile
from app.models.user import User
from app.schemas.auth import AccountType, AuthUser, ConfirmationResendRequest, LoginRequest, PasswordResetConfirm, PasswordResetRequest, RegisterRequest
from app.services.audit_service import write_audit_log

logger = logging.getLogger(__name__)


def normalize_email(email: str) -> str:
    return email.strip().lower()


def require_local_auth_database(db: Session) -> None:
    url = db.get_bind().url
    socket_host = url.query.get("host")
    if url.get_backend_name() == "sqlite":
        return
    if url.get_backend_name() == "postgresql" and (
        (url.host in {"localhost", "127.0.0.1", "::1"} and not socket_host)
        or (not url.host and isinstance(socket_host, str) and socket_host.startswith("/"))
    ):
        return
    raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Local sign-in is unavailable for this database.")


def hash_password_marker(email: str, password: str) -> str:
    message = f"{email}:{password}".encode("utf-8")
    key = settings.jwt_signing_secret.encode("utf-8")
    return hmac_new(key, message, sha256).hexdigest()


def get_or_create_local_user(db: Session, email: str, name: str | None = None, account_type: AccountType = AccountType.EVENT_OWNER) -> User:
    require_local_auth_database(db)
    normalized_email = normalize_email(email)
    user = db.query(User).filter(User.email == normalized_email).first()
    if user:
        if name and not user.name:
            user.name = name
        return user

    user = User(name=name, email=normalized_email, account_type=account_type.value)
    db.add(user)
    db.flush()
    write_audit_log(db, "auth.user_created", actor_user_id=user.id, metadata={"channel": "email"})
    return user


def ensure_user_can_authenticate(user: User) -> None:
    if user.status == "SUSPENDED":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Your Ellenor Events account is suspended. Please contact support.")
    if user.status in {"DELETED", "DELETION_PENDING"} or user.deleted_at is not None:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="This Ellenor Events account is no longer active.")


def supabase_auth_headers(use_service_role: bool = False) -> dict[str, str]:
    key = settings.supabase_service_role_key if use_service_role and settings.supabase_service_role_key else settings.resolved_supabase_anon_key
    if not key:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Supabase key is not configured")
    return {
        "apikey": key,
        "Authorization": f"Bearer {key}",
        "Content-Type": "application/json",
    }


def supabase_auth_url(path: str) -> str:
    supabase_url = settings.resolved_supabase_url
    if not supabase_url:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Supabase URL is not configured")
    return f"{supabase_url.rstrip('/')}/auth/v1/{path.lstrip('/')}"


def lookup_supabase_auth_user(user_id: str) -> dict | None:
    if not settings.supabase_service_role_key:
        return None
    try:
        response = httpx.get(
            supabase_auth_url(f"admin/users/{user_id}"),
            headers=supabase_auth_headers(use_service_role=True),
            timeout=10,
        )
        if response.status_code == status.HTTP_404_NOT_FOUND:
            return None
        response.raise_for_status()
        data = response.json()
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="We could not verify the existing account state. Please try again later.") from exc
    if not isinstance(data, dict):
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="We could not verify the existing account state. Please try again later.")
    return data


def lookup_supabase_auth_user_by_email(email: str) -> dict | None:
    if not settings.supabase_service_role_key:
        return None
    normalized_email = normalize_email(email)
    page = 1
    per_page = 1000
    while True:
        try:
            response = httpx.get(
                supabase_auth_url("admin/users"),
                headers=supabase_auth_headers(use_service_role=True),
                params={"page": page, "per_page": per_page},
                timeout=10,
            )
            response.raise_for_status()
            data = response.json()
        except httpx.HTTPError as exc:
            raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="We could not verify the existing account state. Please try again later.") from exc
        if not isinstance(data, dict):
            raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="We could not verify the existing account state. Please try again later.")
        users = data.get("users")
        if not isinstance(users, list):
            raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="We could not verify the existing account state. Please try again later.")
        for user in users:
            if isinstance(user, dict) and normalize_email(str(user.get("email") or "")) == normalized_email:
                return user
        if len(users) < per_page:
            return None
        page += 1


def lookup_auth_user_from_database(db: Session, email: str) -> dict | None:
    try:
        row = db.execute(
            text(
                "SELECT id::text AS id, email, email_confirmed_at, confirmed_at "
                "FROM auth.users WHERE lower(email) = lower(:email) LIMIT 1"
            ),
            {"email": normalize_email(email)},
        ).mappings().first()
    except SQLAlchemyError:
        return None
    return dict(row) if row else None


def _supabase_password_confirmation_state(email: str, password: str) -> str:
    try:
        response = httpx.post(
            supabase_auth_url("token?grant_type=password"),
            headers=supabase_auth_headers(),
            json={"email": email, "password": password},
            timeout=10,
        )
    except httpx.HTTPError:
        return "unknown"

    if response.status_code == status.HTTP_200_OK:
        return "confirmed"

    try:
        detail = response.json()
    except ValueError:
        detail = {}
    message = str(detail.get("msg") or detail.get("message") or detail.get("error_description") or "").lower()
    if "not confirmed" in message or "email not confirmed" in message:
        return "unconfirmed"
    return "unknown"


def _raise_existing_account_state(email: str, password: str) -> None:
    state = _supabase_password_confirmation_state(email, password)
    if state == "confirmed":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This email already has a confirmed Ellenor Events account. Please sign in instead.")
    if state == "unconfirmed":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="This email already has an Ellenor Events account, but it still needs email confirmation. Check that inbox for the confirmation link, then return to sign in.")
    raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="An account already exists for this email. Please sign in instead.")


def password_reset_redirect_url(request_origin: str | None = None) -> str:
    return settings.auth_redirect_url("/reset-password", request_origin=request_origin)


def signup_confirmation_redirect_url(request_origin: str | None = None) -> str:
    return settings.auth_redirect_url(
        "/login",
        request_origin=request_origin,
        fallback_url=settings.auth_confirmation_redirect_url,
    )


def upsert_public_user_from_supabase_auth(db: Session, auth_user: dict, name: str | None = None) -> User:
    user_id = UUID(auth_user["id"])
    metadata = auth_user.get("user_metadata") or {}
    user_name = name or metadata.get("name") or metadata.get("full_name")
    phone = auth_user.get("phone")
    email = normalize_email(auth_user["email"]) if auth_user.get("email") else None
    requested_account_type = str(metadata.get("account_type") or AccountType.EVENT_OWNER)
    account_type = requested_account_type if requested_account_type in {item.value for item in AccountType} else AccountType.EVENT_OWNER.value

    user = db.query(User).filter(User.id == user_id).first()
    if user:
        if user_name and not user.name:
            user.name = user_name
        if phone and not user.phone:
            user.phone = phone
        if email and not user.email:
            user.email = email
        if user.account_type not in {item.value for item in AccountType}:
            user.account_type = account_type
        return user

    user = User(id=user_id, name=user_name, phone=phone, email=email, account_type=account_type)
    db.add(user)
    db.flush()
    write_audit_log(db, "auth.supabase_user_synced", actor_user_id=user.id)
    return user


def serialize_supabase_auth_user(auth_user: dict) -> AuthUser:
    metadata = auth_user.get("user_metadata") or {}
    return AuthUser(
        id=UUID(auth_user["id"]),
        name=metadata.get("name") or metadata.get("full_name"),
        phone=auth_user.get("phone"),
        email=normalize_email(auth_user["email"]) if auth_user.get("email") else None,
        account_type=metadata.get("account_type") if metadata.get("account_type") in {item.value for item in AccountType} else AccountType.EVENT_OWNER,
    )


def register_with_supabase_password(
    db: Session,
    payload: RegisterRequest,
    request_origin: str | None = None,
) -> tuple[str, User]:
    request_payload = {
        "email": normalize_email(str(payload.email)),
        "password": payload.password,
        "data": {
            key: value
            for key, value in {"name": payload.name, "account_type": payload.account_type.value}.items()
            if value is not None
        },
    }
    signup_url = f"{supabase_auth_url('signup')}?redirect_to={quote(signup_confirmation_redirect_url(request_origin), safe='')}"
    try:
        response = httpx.post(signup_url, headers=supabase_auth_headers(), json=request_payload, timeout=10)
        response.raise_for_status()
    except httpx.HTTPStatusError as exc:
        try:
            error_detail = exc.response.json()
        except ValueError:
            error_detail = {}
        error_message = str(error_detail.get("msg") or error_detail.get("message") or error_detail.get("error_description") or "")
        normalized_message = error_message.lower()
        if "already registered" in normalized_message or "already exists" in normalized_message:
            try:
                _raise_existing_account_state(request_payload["email"], request_payload["password"])
            except HTTPException as state_error:
                raise state_error from exc
        if "not confirmed" in normalized_message:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="This account is not confirmed. Check the email address used to sign up for the confirmation link, then return here to sign in.") from exc
        if exc.response.status_code >= status.HTTP_500_INTERNAL_SERVER_ERROR:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Account creation is temporarily unavailable because email confirmation could not be completed. Please try again in a few minutes.",
            ) from exc
        raise HTTPException(status_code=exc.response.status_code, detail="Supabase Auth rejected account creation") from exc
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Supabase Auth is unavailable") from exc

    data = response.json()
    auth_user = data.get("user") or (data if data.get("id") else None)
    access_token = data.get("access_token") or (data.get("session") or {}).get("access_token")
    if not auth_user:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Supabase Auth response was incomplete")
    if not access_token:
        existing_auth_user = lookup_supabase_auth_user_by_email(request_payload["email"])
        if existing_auth_user:
            confirmed_at = existing_auth_user.get("email_confirmed_at") or existing_auth_user.get("confirmed_at")
            if confirmed_at:
                raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This email already has a confirmed Ellenor Events account. Please sign in instead.")
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="This email already has an Ellenor Events account, but it still needs email confirmation. Check that inbox for the confirmation link, then return to sign in.")
        identities = auth_user.get("identities")
        if isinstance(identities, list) and not identities:
            _raise_existing_account_state(request_payload["email"], request_payload["password"])
        raise HTTPException(status_code=status.HTTP_202_ACCEPTED, detail="Account created. Confirm the email address before signing in.")

    user = upsert_public_user_from_supabase_auth(db, auth_user, name=payload.name)
    write_audit_log(db, "auth.supabase_password_registered", actor_user_id=user.id)
    return access_token, user


def login_with_supabase_password(db: Session, payload: LoginRequest) -> tuple[str, User, AuthUser, dict]:
    request_payload = {"email": normalize_email(str(payload.email)), "password": payload.password}
    try:
        response = httpx.post(
            supabase_auth_url("token?grant_type=password"),
            headers=supabase_auth_headers(),
            json=request_payload,
            timeout=10,
        )
        response.raise_for_status()
    except httpx.HTTPStatusError as exc:
        try:
            error_detail = exc.response.json()
        except ValueError:
            error_detail = {}
        error_message = str(error_detail.get("msg") or error_detail.get("message") or "")
        error_code = error_detail.get("error_code") or error_detail.get("code")
        if error_code == "email_not_confirmed" or "not confirmed" in error_message.lower():
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Email address is not confirmed") from exc
        provider_status = exc.response.status_code
        if provider_status == 429:
            raise HTTPException(status_code=429, detail="Too many sign-in attempts. Wait a few minutes before trying again.") from exc
        if error_code == "invalid_credentials" or "invalid login credentials" in error_message.lower():
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password") from exc
        logger.warning("auth_password_provider_rejected status=%s", provider_status)
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Sign-in is temporarily unavailable. Please try again in a few minutes.") from exc
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Supabase Auth is unavailable") from exc

    data = response.json()
    auth_user = data.get("user")
    access_token = data.get("access_token")
    if not auth_user or not access_token:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Supabase Auth response was incomplete")

    local_user = upsert_public_user_from_supabase_auth(db, auth_user)
    ensure_user_can_authenticate(local_user)
    return access_token, local_user, serialize_supabase_auth_user(auth_user), data


def refresh_supabase_session(db: Session, refresh_token: str) -> tuple[dict, User, AuthUser]:
    logger.info("auth_refresh_started")
    try:
        response = httpx.post(
            supabase_auth_url("token?grant_type=refresh_token"),
            headers=supabase_auth_headers(),
            json={"refresh_token": refresh_token},
            timeout=10,
        )
        response.raise_for_status()
    except httpx.HTTPStatusError as exc:
        logger.warning("auth_refresh_failed", extra={"reason": "provider_rejected"})
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Your sign-in session has ended. Please sign in again.") from exc
    except httpx.HTTPError as exc:
        logger.warning("auth_refresh_failed", extra={"reason": "provider_unavailable"})
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Supabase Auth is unavailable") from exc

    data = response.json()
    auth_user = data.get("user")
    if not isinstance(auth_user, dict) or not data.get("access_token") or not data.get("refresh_token"):
        logger.error("auth_refresh_failed", extra={"reason": "incomplete_provider_response"})
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Supabase Auth refresh response was incomplete")

    local_user = upsert_public_user_from_supabase_auth(db, auth_user)
    ensure_user_can_authenticate(local_user)
    logger.info("auth_refresh_succeeded")
    return data, local_user, serialize_supabase_auth_user(auth_user)


def resend_signup_confirmation(
    db: Session,
    payload: ConfirmationResendRequest,
    request_origin: str | None = None,
    request_ip: str | None = None,
) -> None:
    from datetime import datetime, timedelta, timezone

    contact = normalize_email(str(payload.email))
    local_user = db.query(User).filter(User.email == contact).first()
    auth_user = None
    if local_user:
        auth_user = lookup_supabase_auth_user(str(local_user.id))
    if not auth_user:
        auth_user = lookup_supabase_auth_user_by_email(contact)
    if not auth_user:
        auth_user = lookup_auth_user_from_database(db, contact)
    if auth_user and (auth_user.get("email_confirmed_at") or auth_user.get("confirmed_at")):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This Ellenor Events account is already confirmed. Please sign in instead.")
    cutoff = datetime.now(timezone.utc) - timedelta(minutes=settings.otp_rate_limit_window_minutes)
    recent = (
        db.query(AuthChallenge)
        .filter(
            AuthChallenge.contact == contact,
            AuthChallenge.purpose == "signup_confirmation",
            AuthChallenge.requested_at >= cutoff,
        )
        .count()
    )
    if recent >= settings.otp_rate_limit_max_attempts:
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Please wait a few minutes before requesting another confirmation email.")

    redirect_to = quote(signup_confirmation_redirect_url(request_origin), safe="")
    try:
        response = httpx.post(
            f"{supabase_auth_url('resend')}?redirect_to={redirect_to}",
            headers=supabase_auth_headers(),
            json={"type": "signup", "email": contact},
            timeout=10,
        )
        response.raise_for_status()
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code == status.HTTP_429_TOO_MANY_REQUESTS:
            raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Please wait a few minutes before requesting another confirmation email.") from exc
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="The confirmation email could not be sent. Please try again later.") from exc
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Supabase Auth is unavailable") from exc

    db.add(
        AuthChallenge(
            contact=contact,
            channel="email",
            purpose="signup_confirmation",
            code_hash="supabase_confirmation",
            status="pending",
            request_ip=request_ip,
            expires_at=datetime.now(timezone.utc) + timedelta(minutes=settings.otp_expire_minutes),
        )
    )


def delete_supabase_auth_user(user_id: UUID, *, missing_ok: bool = False) -> None:
    if not settings.supabase_service_role_key:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Account deletion is not available until the server is configured for secure account administration.")
    try:
        response = httpx.delete(
            supabase_auth_url(f"admin/users/{user_id}"),
            headers=supabase_auth_headers(use_service_role=True),
            timeout=10,
        )
        response.raise_for_status()
    except httpx.HTTPStatusError as exc:
        if missing_ok and exc.response.status_code == status.HTTP_404_NOT_FOUND:
            return
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="The account remains pending deletion. An administrator can retry the account closure from the admin area.") from exc
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="The account remains pending deletion because authentication could not be reached. An administrator can retry the account closure from the admin area.") from exc


def soft_delete_local_user(db: Session, user: User) -> None:
    user.status = "DELETED"
    user.deleted_at = datetime.now(timezone.utc)
    user.name = "Deleted Ellenor Events account"
    user.email = f"deleted-{user.id}@deleted.ellenor.events"
    user.phone = None
    profile = db.query(VendorProfile).filter(VendorProfile.user_id == user.id).first()
    if profile:
        profile.status = "suspended"
        profile.updated_at = datetime.now(timezone.utc)


def request_supabase_password_reset(payload: PasswordResetRequest, request_origin: str | None = None) -> None:
    redirect_to = quote(password_reset_redirect_url(request_origin), safe="")
    try:
        response = httpx.post(
            f"{supabase_auth_url('recover')}?redirect_to={redirect_to}",
            headers=supabase_auth_headers(),
            json={"email": normalize_email(str(payload.email))},
            timeout=10,
        )
        response.raise_for_status()
    except httpx.HTTPStatusError as exc:
        provider_response = exc.response
        try:
            provider_payload = provider_response.json()
        except ValueError:
            provider_payload = {}
        logger.warning(
            "Supabase password reset request rejected: status=%s error_code=%s request_id=%s",
            provider_response.status_code,
            provider_payload.get("error_code") if isinstance(provider_payload, dict) else None,
            getattr(provider_response, "headers", {}).get("x-sb-request-id"),
        )
        if exc.response.status_code == status.HTTP_429_TOO_MANY_REQUESTS:
            raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Too many reset emails. Please wait before trying again.") from exc
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Password reset emails are temporarily unavailable. Please try again in a few minutes. If the email still does not arrive, contact Ellenor Events support.",
        ) from exc
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Supabase Auth is unavailable") from exc


def confirm_supabase_password_reset(payload: PasswordResetConfirm) -> None:
    try:
        response = httpx.put(
            supabase_auth_url("user"),
            headers={**supabase_auth_headers(), "Authorization": f"Bearer {payload.access_token}"},
            json={"password": payload.password},
            timeout=10,
        )
        response.raise_for_status()
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code in {status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN}:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Reset link is invalid or expired. Request a new password reset email.") from exc
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Password could not be updated.") from exc
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Supabase Auth is unavailable") from exc
