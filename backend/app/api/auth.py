from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import create_access_token
from app.db.session import get_db
from app.models.user import User
from app.schemas.auth import AuthMessage, AuthToken, AuthUser, ConfirmationResendRequest, LoginRequest, PasswordResetConfirm, PasswordResetRequest, RegisterRequest, SessionRefreshRequest
from app.api.dependencies import CurrentUser, get_current_user, trusted_backend_write
from app.services.auth_service import confirm_supabase_password_reset, delete_supabase_auth_user, ensure_user_can_authenticate, get_or_create_local_user, login_with_supabase_password, refresh_supabase_session, register_with_supabase_password, request_supabase_password_reset, resend_signup_confirmation, soft_delete_local_user

router = APIRouter()


def request_origin(request: Request) -> str | None:
    origin = (
        request.headers.get("x-ellenor-frontend-origin")
        or request.headers.get("origin")
        or request.headers.get("x-forwarded-origin")
    )
    if origin:
        return origin
    forwarded_host = request.headers.get("x-forwarded-host") or request.headers.get("host")
    vercel_host = request.headers.get("x-vercel-deployment-url") or request.headers.get("x-vercel-url")
    if request.headers.get("x-vercel-id") or vercel_host:
        return settings.production_frontend_url
    if not forwarded_host:
        hostname = request.url.hostname
        if hostname and hostname not in {"localhost", "127.0.0.1", "::1"}:
            return settings.production_frontend_url
        return settings.frontend_url
    forwarded_proto = request.headers.get("x-forwarded-proto") or request.url.scheme
    if forwarded_host.endswith(".vercel.app"):
        return settings.production_frontend_url
    forwarded_hostname = forwarded_host.rsplit(":", 1)[0].strip("[]").lower()
    if forwarded_hostname not in {"localhost", "127.0.0.1", "::1"}:
        return settings.production_frontend_url
    return settings.frontend_url or f"{forwarded_proto}://{forwarded_host}"


def serialize_auth_token(token: str, user) -> AuthToken:
    return AuthToken(
        access_token=token,
        user=AuthUser(id=user.id, name=user.name, phone=user.phone, email=user.email, account_type=user.account_type, status=user.status),
    )


@router.post("/register", response_model=AuthToken, responses={202: {"model": AuthMessage}})
def register(request: Request, payload: RegisterRequest, db: Session = Depends(get_db)) -> AuthToken:
    if settings.auth_provider == "supabase":
        token, user = register_with_supabase_password(db, payload, request_origin=request_origin(request))
        db.commit()
        return serialize_auth_token(token, user)

    user = get_or_create_local_user(db, str(payload.email), name=payload.name, account_type=payload.account_type)
    ensure_user_can_authenticate(user)
    token = create_access_token(user.id, extra_claims={"auth_provider": "local_dev"})
    db.commit()
    return serialize_auth_token(token, user)


@router.post("/login", response_model=AuthToken)
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> AuthToken:
    if settings.auth_provider == "supabase":
        token, local_user, auth_user, session = login_with_supabase_password(db, payload)
        db.commit()
        auth_user.account_type = local_user.account_type
        auth_user.status = local_user.status
        return AuthToken(
            access_token=token,
            refresh_token=session.get("refresh_token"),
            expires_in=session.get("expires_in"),
            expires_at=session.get("expires_at"),
            user=auth_user,
        )

    user = get_or_create_local_user(db, str(payload.email))
    ensure_user_can_authenticate(user)
    token = create_access_token(user.id, extra_claims={"auth_provider": "local_dev"})
    db.commit()
    return serialize_auth_token(token, user)


@router.post("/refresh", response_model=AuthToken)
def refresh_session(payload: SessionRefreshRequest, db: Session = Depends(get_db)) -> AuthToken:
    if not settings.uses_remote_supabase_auth:
        raise HTTPException(status_code=401, detail="Session refresh is not available")
    session, user, auth_user = refresh_supabase_session(db, payload.refresh_token)
    db.commit()
    return AuthToken(
        access_token=session["access_token"],
        refresh_token=session["refresh_token"],
        expires_in=session.get("expires_in"),
        expires_at=session.get("expires_at"),
        user=auth_user,
    )


@router.post("/confirmation/resend", response_model=AuthMessage)
def resend_confirmation(request: Request, payload: ConfirmationResendRequest, db: Session = Depends(get_db)) -> AuthMessage:
    if settings.auth_provider == "supabase":
        resend_signup_confirmation(
            db,
            payload,
            request_origin=request_origin(request),
            request_ip=request.client.host if request.client else None,
        )
        db.commit()
    return AuthMessage(
        status="ok",
        message="If this email has an account awaiting confirmation, a new confirmation link has been sent. Check your inbox and spam folder.",
    )


@router.post("/password-reset/request", response_model=AuthMessage)
def request_password_reset(request: Request, payload: PasswordResetRequest) -> AuthMessage:
    if settings.uses_remote_supabase_auth:
        request_supabase_password_reset(payload, request_origin=request_origin(request))
    return AuthMessage(
        status="ok",
        message="If an account exists for that email, the reset request was accepted. Check your inbox and spam folder. If nothing arrives within a few minutes, try again or contact Ellenor Events support.",
    )


@router.post("/password-reset/confirm", response_model=AuthMessage)
def confirm_password_reset(payload: PasswordResetConfirm) -> AuthMessage:
    if settings.uses_remote_supabase_auth:
        confirm_supabase_password_reset(payload)
    return AuthMessage(status="ok", message="Password updated. You can now sign in with the new password.")


@router.delete("/me", response_model=AuthMessage)
def delete_my_account(current_user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)) -> AuthMessage:
    user = db.query(User).filter(User.id == current_user.id).first()
    if not user:
        return AuthMessage(status="ok", message="Your account is already inactive.")
    if settings.auth_provider == "supabase":
        with trusted_backend_write(db):
            user.status = "DELETION_PENDING"
            db.commit()
        delete_supabase_auth_user(current_user.id, missing_ok=True)
    with trusted_backend_write(db):
        soft_delete_local_user(db, user)
    db.commit()
    return AuthMessage(status="ok", message="Your Ellenor Events account has been closed. Your event history remains protected for record-keeping.")
