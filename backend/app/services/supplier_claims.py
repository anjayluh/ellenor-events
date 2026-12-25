from datetime import datetime, timedelta, timezone
from hashlib import sha256
from secrets import token_urlsafe
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.api.dependencies import CurrentUser, resolve_supabase_user_from_token, trusted_backend_write
from app.core.config import settings
from app.models.vendor import SupplierClaimInvite, SupplierIdentity, Vendor
from app.models.vendor_portal import VendorProfile
from app.services.audit_service import write_audit_log
from app.services.email_provider import EmailDeliveryError, get_email_provider
from app.services.email_service import text_to_html
from app.services.supplier_directory import lock_directory


def token_digest(token: str) -> str:
    return sha256(token.encode()).hexdigest()


def send_supplier_claim(db: Session, project, vendor: Vendor, actor_id: UUID, email: str) -> None:
    lock_directory(db, project)
    if not vendor.supplier_identity_id or vendor.provider_user_id:
        raise HTTPException(409, "Save an unlinked supplier in the account directory before inviting them.")
    with trusted_backend_write(db):
        identity = db.query(SupplierIdentity).filter_by(id=vendor.supplier_identity_id).with_for_update().one()
        if identity.provider_user_id:
            raise HTTPException(409, "This business is already linked to a provider.")
        now = datetime.now(timezone.utc)
        for previous in db.query(SupplierClaimInvite).filter_by(supplier_identity_id=identity.id, claimed_at=None, revoked_at=None).all():
            previous.revoked_at = now
        token = token_urlsafe(32)
        invite = SupplierClaimInvite(supplier_identity_id=identity.id, project_id=project.id, vendor_id=vendor.id,
                                     invited_email=email.casefold(), token_hash=token_digest(token), created_by=actor_id,
                                     expires_at=now + timedelta(days=7))
        db.add(invite)
        db.flush()
        invite_id = invite.id
    db.commit()
    origin = settings.production_frontend_url if settings.is_deployed_production else settings.frontend_url
    link = f"{origin.rstrip('/')}/supplier-claim#token={token}"
    body = (f"Hello,\n\nYou have been invited to connect {identity.name} to Ellenor Events. "
            f"Sign in to your service-provider account with this email to review and accept. "
            f"This does not give you access to the event workspace.\n\n{link}\n\n"
            "If you were not expecting this invitation, you can ignore it.\n\nEllenor Events")
    try:
        result = get_email_provider().send(notification_id=invite_id, recipient=email,
            subject="Ellenor Events supplier invitation", text_body=body, html_body=text_to_html(body))
        if not result.accepted:
            raise EmailDeliveryError("Email was not accepted")
    except EmailDeliveryError as exc:
        with trusted_backend_write(db):
            db.query(SupplierClaimInvite).filter_by(id=invite_id).one().revoked_at = datetime.now(timezone.utc)
        db.commit()
        raise HTTPException(502, "The invitation could not be sent. Please try again.") from exc
    with trusted_backend_write(db):
        write_audit_log(db, "supplier.claim_invited", actor_user_id=actor_id, project_id=project.id,
                        metadata={"supplier_identity_id": str(identity.id), "invite_id": str(invite_id)})
    db.commit()


def accept_supplier_claim(db: Session, user: CurrentUser, bearer: str, token: str) -> None:
    if not settings.uses_remote_supabase_auth or user.account_type != "SERVICE_PROVIDER":
        raise HTTPException(403, "A verified service-provider account is required.")
    auth_id, auth_user = resolve_supabase_user_from_token(bearer)
    if auth_id != user.id or not (auth_user.get("email_confirmed_at") or auth_user.get("confirmed_at")):
        raise HTTPException(403, "Confirm your email before accepting this invitation.")
    email = str(auth_user.get("email") or "").casefold()
    with trusted_backend_write(db):
        invite = db.query(SupplierClaimInvite).filter_by(token_hash=token_digest(token)).with_for_update().first()
        if not invite or invite.revoked_at or invite.claimed_at:
            raise HTTPException(404, "Invitation not found or no longer available.")
        expiry = invite.expires_at.replace(tzinfo=timezone.utc) if invite.expires_at.tzinfo is None else invite.expires_at
        if expiry <= datetime.now(timezone.utc) or email != invite.invited_email:
            raise HTTPException(403, "This invitation has expired or is for a different email.")
        if not db.query(VendorProfile).filter_by(user_id=user.id, status="active").first():
            raise HTTPException(409, "Complete your provider profile before accepting.")
        identity = db.query(SupplierIdentity).filter_by(id=invite.supplier_identity_id).with_for_update().one()
        vendor = db.query(Vendor).filter_by(id=invite.vendor_id, project_id=invite.project_id).with_for_update().one()
        conflict = db.query(SupplierIdentity).filter_by(customer_account_id=identity.customer_account_id, provider_user_id=user.id).first()
        other_vendor = db.query(Vendor).filter_by(project_id=invite.project_id, provider_user_id=user.id).first()
        if (identity.provider_user_id not in (None, user.id) or (conflict and conflict.id != identity.id)
                or (other_vendor and other_vendor.id != vendor.id) or vendor.supplier_identity_id != identity.id):
            raise HTTPException(409, "This business needs an administrator to review its existing links.")
        identity.provider_user_id = user.id
        vendor.provider_user_id = user.id
        invite.claimed_by = user.id
        invite.claimed_at = datetime.now(timezone.utc)
        write_audit_log(db, "supplier.claim_accepted", actor_user_id=user.id, project_id=invite.project_id,
                        metadata={"supplier_identity_id": str(identity.id), "invite_id": str(invite.id)})
        db.flush()
    db.commit()
