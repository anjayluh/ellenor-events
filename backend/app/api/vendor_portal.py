from datetime import datetime, timedelta, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.api.dependencies import CurrentUser, get_current_user, get_project_membership, membership_role
from app.core.permissions import VENDORS_MANAGE_PERMISSION, PROJECT_ADMIN_ROLES, require_permission
from app.db.session import get_db
from app.models.vendor_portal import VendorBooking, VendorPayment, VendorPortfolioItem, VendorProfile
from app.models.project import Project
from app.models.user import User
from app.schemas.vendor_portal import (
    VendorBookingCreate,
    VendorBookingRead,
    VendorBookingUpdate,
    VendorPaymentCreate,
    VendorPaymentRead,
    VendorPortfolioCreate,
    VendorPortfolioRead,
    VendorProfilePublicRead,
    VendorProfileRead,
    VendorProfileUpsert,
)
from app.services.audit_service import write_audit_log

router = APIRouter()


def require_service_provider(current_user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
    if current_user.account_type != "SERVICE_PROVIDER":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="This area is for service providers. Create a provider account to continue.")
    return current_user


def get_vendor_profile_or_404(db: Session, user_id: UUID) -> VendorProfile:
    profile = db.query(VendorProfile).filter(VendorProfile.user_id == user_id).first()
    if not profile:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Vendor profile not found")
    return profile


def get_active_provider_profile_or_404(db: Session, user_id: UUID) -> VendorProfile:
    profile = (
        db.query(VendorProfile)
        .join(User, User.id == VendorProfile.user_id)
        .filter(
            VendorProfile.user_id == user_id,
            VendorProfile.status == "active",
            User.account_type == "SERVICE_PROVIDER",
            User.status == "ACTIVE",
            User.deleted_at.is_(None),
        )
        .first()
    )
    if not profile:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Vendor profile not found")
    return profile


def get_booking_or_404(db: Session, booking_id: UUID) -> VendorBooking:
    booking = db.query(VendorBooking).filter(VendorBooking.id == booking_id).first()
    if not booking:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Vendor booking not found")
    return booking


def serialize_vendor_booking(db: Session, booking: VendorBooking) -> VendorBookingRead:
    project = db.query(Project).filter(Project.id == booking.project_id).first()
    return VendorBookingRead(
        id=booking.id,
        project_id=booking.project_id,
        vendor_user_id=booking.vendor_user_id,
        requested_by=booking.requested_by,
        status=booking.status,
        meeting_requested_at=booking.meeting_requested_at,
        meeting_notes=booking.meeting_notes,
        project_title=project.title if project else None,
        event_date=project.event_date if project else None,
    )


def escape_ics_text(value: str) -> str:
    return value.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\r\n", "\\n").replace("\n", "\\n")


def format_ics_datetime(value: datetime) -> str:
    normalized = value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    return normalized.astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def vendor_booking_calendar_response(booking: VendorBooking, project: Project) -> Response:
    if booking.meeting_requested_at is None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Schedule the provider meeting before adding it to a calendar")
    starts_at = booking.meeting_requested_at
    ends_at = starts_at + timedelta(hours=1)
    summary = f"Ellenor Events · {project.title}"
    description = booking.meeting_notes or "Provider meeting for an Ellenor Events event."
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Ellenor Events//Provider Meeting//EN",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        "BEGIN:VEVENT",
        f"UID:vendor-booking-{booking.id}@ellenor-events",
        f"DTSTAMP:{format_ics_datetime(datetime.now(timezone.utc))}",
        f"DTSTART:{format_ics_datetime(starts_at)}",
        f"DTEND:{format_ics_datetime(ends_at)}",
        f"SUMMARY:{escape_ics_text(summary)}",
        f"DESCRIPTION:{escape_ics_text(description)}",
        "END:VEVENT",
        "END:VCALENDAR",
        "",
    ]
    return Response(
        content="\r\n".join(lines),
        media_type="text/calendar",
        headers={"Content-Disposition": f'attachment; filename="ellenor-provider-meeting-{booking.id}.ics"'},
    )


@router.get("/marketplace", response_model=list[VendorProfilePublicRead])
def list_vendor_marketplace(category: str | None = None, db: Session = Depends(get_db)):
    query = db.query(VendorProfile).join(User, User.id == VendorProfile.user_id).filter(VendorProfile.status == "active", User.account_type == "SERVICE_PROVIDER", User.status == "ACTIVE", User.deleted_at.is_(None))
    if category:
        query = query.filter(VendorProfile.category == category)
    return query.order_by(VendorProfile.business_name.asc()).all()


@router.get("/marketplace/{vendor_user_id}/portfolio", response_model=list[VendorPortfolioRead])
def vendor_marketplace_portfolio(vendor_user_id: UUID, db: Session = Depends(get_db)):
    get_active_provider_profile_or_404(db, vendor_user_id)
    return db.query(VendorPortfolioItem).filter(VendorPortfolioItem.vendor_user_id == vendor_user_id).order_by(VendorPortfolioItem.created_at.desc()).all()


@router.get("/portal/profile", response_model=VendorProfileRead)
def get_my_vendor_profile(current_user: CurrentUser = Depends(require_service_provider), db: Session = Depends(get_db)):
    return get_vendor_profile_or_404(db, current_user.id)


@router.put("/portal/profile", response_model=VendorProfileRead)
def upsert_my_vendor_profile(payload: VendorProfileUpsert, current_user: CurrentUser = Depends(require_service_provider), db: Session = Depends(get_db)):
    profile = db.query(VendorProfile).filter(VendorProfile.user_id == current_user.id).first()
    if not profile:
        profile = VendorProfile(user_id=current_user.id, **payload.model_dump())
        db.add(profile)
    else:
        for field, value in payload.model_dump().items():
            setattr(profile, field, value)
        profile.updated_at = datetime.now(timezone.utc)
    write_audit_log(db, "vendor.profile_upserted", actor_user_id=current_user.id)
    db.commit()
    db.refresh(profile)
    return profile


@router.get("/portal/portfolio", response_model=list[VendorPortfolioRead])
def list_my_portfolio(current_user: CurrentUser = Depends(require_service_provider), db: Session = Depends(get_db)):
    get_vendor_profile_or_404(db, current_user.id)
    return db.query(VendorPortfolioItem).filter(VendorPortfolioItem.vendor_user_id == current_user.id).order_by(VendorPortfolioItem.created_at.desc()).all()


@router.post("/portal/portfolio", response_model=VendorPortfolioRead)
def create_my_portfolio_item(payload: VendorPortfolioCreate, current_user: CurrentUser = Depends(require_service_provider), db: Session = Depends(get_db)):
    get_vendor_profile_or_404(db, current_user.id)
    item = VendorPortfolioItem(vendor_user_id=current_user.id, **payload.model_dump())
    db.add(item)
    write_audit_log(db, "vendor.portfolio_created", actor_user_id=current_user.id)
    db.commit()
    db.refresh(item)
    return item


@router.delete("/portal/portfolio/{item_id}")
def delete_my_portfolio_item(item_id: UUID, current_user: CurrentUser = Depends(require_service_provider), db: Session = Depends(get_db)):
    item = db.query(VendorPortfolioItem).filter(VendorPortfolioItem.id == item_id, VendorPortfolioItem.vendor_user_id == current_user.id).first()
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Portfolio item not found")
    db.delete(item)
    write_audit_log(db, "vendor.portfolio_deleted", actor_user_id=current_user.id, metadata={"item_id": str(item_id)})
    db.commit()
    return {"status": "deleted"}


@router.get("/portal/bookings", response_model=list[VendorBookingRead])
def list_my_vendor_bookings(current_user: CurrentUser = Depends(require_service_provider), db: Session = Depends(get_db)):
    get_vendor_profile_or_404(db, current_user.id)
    bookings = db.query(VendorBooking).filter(VendorBooking.vendor_user_id == current_user.id).order_by(VendorBooking.created_at.desc()).all()
    return [serialize_vendor_booking(db, booking) for booking in bookings]


@router.patch("/portal/bookings/{booking_id}", response_model=VendorBookingRead)
def update_my_vendor_booking(booking_id: UUID, payload: VendorBookingUpdate, current_user: CurrentUser = Depends(require_service_provider), db: Session = Depends(get_db)):
    booking = get_booking_or_404(db, booking_id)
    if booking.vendor_user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Vendor booking access required")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(booking, field, value)
    booking.updated_at = datetime.now(timezone.utc)
    write_audit_log(db, "vendor.booking_updated", actor_user_id=current_user.id, project_id=booking.project_id, metadata={"booking_id": str(booking_id)})
    db.commit()
    db.refresh(booking)
    return serialize_vendor_booking(db, booking)


@router.get("/portal/bookings/{booking_id}/calendar.ics")
def download_my_vendor_booking_calendar(booking_id: UUID, current_user: CurrentUser = Depends(require_service_provider), db: Session = Depends(get_db)):
    booking = get_booking_or_404(db, booking_id)
    if booking.vendor_user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Vendor booking access required")
    project = db.query(Project).filter(Project.id == booking.project_id).first()
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
    return vendor_booking_calendar_response(booking, project)


@router.get("/portal/bookings/{booking_id}/payments", response_model=list[VendorPaymentRead])
def list_vendor_payments(booking_id: UUID, current_user: CurrentUser = Depends(require_service_provider), db: Session = Depends(get_db)):
    booking = get_booking_or_404(db, booking_id)
    if booking.vendor_user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Vendor booking access required")
    return db.query(VendorPayment).filter(VendorPayment.booking_id == booking_id).order_by(VendorPayment.created_at.desc()).all()


@router.post("/portal/bookings/{booking_id}/payments", response_model=VendorPaymentRead)
def create_vendor_payment(booking_id: UUID, payload: VendorPaymentCreate, current_user: CurrentUser = Depends(require_service_provider), db: Session = Depends(get_db)):
    booking = get_booking_or_404(db, booking_id)
    if booking.vendor_user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Vendor booking access required")
    payment = VendorPayment(booking_id=booking_id, **payload.model_dump())
    db.add(payment)
    write_audit_log(db, "vendor.payment_recorded", actor_user_id=current_user.id, project_id=booking.project_id, metadata={"booking_id": str(booking_id)})
    db.commit()
    db.refresh(payment)
    return payment


@router.get("/projects/{project_id}/bookings", response_model=list[VendorBookingRead])
def list_project_vendor_bookings(project_id: UUID, membership=Depends(get_project_membership), db: Session = Depends(get_db)):
    require_permission(membership_role(membership), getattr(membership, "permissions_json", None), PROJECT_ADMIN_ROLES, VENDORS_MANAGE_PERMISSION)
    bookings = db.query(VendorBooking).filter(VendorBooking.project_id == project_id).order_by(VendorBooking.created_at.desc()).all()
    return [serialize_vendor_booking(db, booking) for booking in bookings]


@router.post("/projects/{project_id}/bookings", response_model=VendorBookingRead)
def create_project_vendor_booking(
    project_id: UUID,
    payload: VendorBookingCreate,
    current_user: CurrentUser = Depends(get_current_user),
    membership=Depends(get_project_membership),
    db: Session = Depends(get_db),
):
    require_permission(membership_role(membership), getattr(membership, "permissions_json", None), PROJECT_ADMIN_ROLES, VENDORS_MANAGE_PERMISSION)
    get_active_provider_profile_or_404(db, payload.vendor_user_id)
    booking = VendorBooking(project_id=project_id, requested_by=current_user.id, **payload.model_dump())
    db.add(booking)
    write_audit_log(db, "vendor.booking_requested", actor_user_id=current_user.id, project_id=project_id, metadata={"vendor_user_id": str(payload.vendor_user_id)})
    db.commit()
    db.refresh(booking)
    return serialize_vendor_booking(db, booking)


@router.get("/projects/{project_id}/bookings/{booking_id}/calendar.ics")
def download_project_vendor_booking_calendar(project_id: UUID, booking_id: UUID, membership=Depends(get_project_membership), db: Session = Depends(get_db)):
    require_permission(membership_role(membership), getattr(membership, "permissions_json", None), PROJECT_ADMIN_ROLES, VENDORS_MANAGE_PERMISSION)
    booking = db.query(VendorBooking).filter(VendorBooking.id == booking_id, VendorBooking.project_id == project_id).first()
    if not booking:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Vendor booking not found")
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
    return vendor_booking_calendar_response(booking, project)
