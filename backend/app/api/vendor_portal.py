from datetime import datetime, timedelta, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Security, status
from fastapi.security import HTTPAuthorizationCredentials
from fastapi.responses import Response
from sqlalchemy import String, cast, or_, text
from sqlalchemy.orm import Session

from app.api.dependencies import CurrentUser, bearer_scheme, get_current_user, get_project_membership, membership_role, trusted_backend_write
from app.core.config import settings
from app.core.permissions import VENDORS_MANAGE_PERMISSION, PROJECT_ADMIN_ROLES, require_permission, require_role
from app.db.session import get_db
from app.models.vendor_catalog import VendorEnquiry, VendorMedia, VendorPackage, VendorPackageService, VendorService
from app.models.vendor_portal import VendorBooking, VendorPayment, VendorPortfolioItem, VendorProfile
from app.models.project import Project
from app.models.budget import ProjectBudgetItem
from app.models.user import User
from app.models.vendor import Vendor
from app.schemas.budget import ProjectBudgetItemCreate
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
from app.schemas.vendor_catalog import (
    VendorEnquiryCreate,
    VendorEnquiryRead,
    VendorEnquiryResponse,
    VendorMarketplaceDetailRead,
    VendorMediaRead,
    VendorPackageCreate,
    VendorPackageRead,
    VendorPackageUpdate,
    VendorQuoteApproval,
    VendorQuoteConfirmation,
    ManualSupplierQuote,
    VendorServiceCreate,
    VendorServiceRead,
    VendorServiceUpdate,
)
from app.services.audit_service import write_audit_log
from app.services.project_budget_service import create_budget_item, require_budget_manager
from app.schemas.vendor import SupplierClaimRequest
from app.services.supplier_claims import accept_supplier_claim

router = APIRouter()


@router.post("/supplier-claims/accept")
def accept_claim(payload: SupplierClaimRequest, current_user: CurrentUser = Depends(get_current_user),
                 credentials: HTTPAuthorizationCredentials = Security(bearer_scheme), db: Session = Depends(get_db)):
    accept_supplier_claim(db, current_user, credentials.credentials, payload.token)
    return {"status": "linked"}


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


def serialize_service(service: VendorService) -> VendorServiceRead:
    return VendorServiceRead.model_validate(service)


def serialize_package(db: Session, package: VendorPackage) -> VendorPackageRead:
    service_ids = [row.service_id for row in db.query(VendorPackageService).filter(VendorPackageService.package_id == package.id).all()]
    return VendorPackageRead.model_validate({
        "id": package.id,
        "vendor_user_id": package.vendor_user_id,
        "name": package.name,
        "description": package.description,
        "price_amount": package.price_amount,
        "currency": package.currency,
        "price_unit": package.price_unit,
        "inclusions": package.inclusions,
        "exclusions": package.exclusions,
        "optional_extras": package.optional_extras,
        "promotional_label": package.promotional_label,
        "image_url": package.image_url,
        "is_active": package.is_active,
        "sort_order": package.sort_order,
        "service_ids": service_ids,
        "created_at": package.created_at,
        "updated_at": package.updated_at,
    })


def serialize_marketplace_detail(db: Session, profile: VendorProfile) -> VendorMarketplaceDetailRead:
    services = db.query(VendorService).filter(VendorService.vendor_user_id == profile.user_id, VendorService.is_active.is_(True)).order_by(VendorService.sort_order, VendorService.name).all()
    packages = db.query(VendorPackage).filter(VendorPackage.vendor_user_id == profile.user_id, VendorPackage.is_active.is_(True)).order_by(VendorPackage.sort_order, VendorPackage.name).all()
    media = db.query(VendorMedia).filter(VendorMedia.vendor_user_id == profile.user_id, VendorMedia.is_public.is_(True)).order_by(VendorMedia.sort_order, VendorMedia.created_at.desc()).all()
    portfolio = db.query(VendorPortfolioItem).filter(VendorPortfolioItem.vendor_user_id == profile.user_id).order_by(VendorPortfolioItem.created_at.desc()).all()
    return VendorMarketplaceDetailRead.model_validate({
        "user_id": profile.user_id,
        "business_name": profile.business_name,
        "category": profile.category,
        "contact_email": profile.contact_email,
        "contact_phone": profile.contact_phone,
        "location": profile.location,
        "bio": profile.bio,
        "status": profile.status,
        "portfolio": [{"id": item.id, "vendor_user_id": item.vendor_user_id, "title": item.title, "image_url": item.image_url, "caption": item.caption} for item in portfolio],
        "media": [VendorMediaRead.model_validate(item) for item in media],
        "services": [serialize_service(item) for item in services],
        "packages": [serialize_package(db, item) for item in packages],
    })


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
        project_vendor_id=booking.project_vendor_id,
        requested_by=booking.requested_by,
        enquiry_id=booking.enquiry_id,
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
def list_vendor_marketplace(
    category: str | None = None, q: str | None = Query(default=None, max_length=120),
    limit: int | None = Query(default=None, ge=1, le=100), db: Session = Depends(get_db),
):
    cover_image = (
        db.query(VendorMedia.media_url)
        .filter(
            VendorMedia.vendor_user_id == VendorProfile.user_id,
            VendorMedia.is_public.is_(True),
            VendorMedia.media_kind.in_(("COVER", "PROFILE")),
        )
        .order_by(VendorMedia.sort_order, VendorMedia.created_at.desc(), VendorMedia.id)
        .limit(1)
        .correlate(VendorProfile)
        .scalar_subquery()
    )
    query = db.query(VendorProfile, cover_image.label("cover_image_url")).join(
        User, User.id == VendorProfile.user_id
    ).filter(
        VendorProfile.status == "active",
        User.account_type == "SERVICE_PROVIDER",
        User.status == "ACTIVE",
        User.deleted_at.is_(None),
    )
    if category:
        query = query.filter(or_(
            VendorProfile.category == category,
            cast(VendorProfile.category_aliases, String).icontains(f'"{category}"', autoescape=True),
        ))
    if q and (term := q.strip()):
        matching_service = db.query(VendorService.id).filter(
            VendorService.vendor_user_id == VendorProfile.user_id, VendorService.is_active.is_(True),
            or_(VendorService.name.icontains(term, autoescape=True), VendorService.category.icontains(term, autoescape=True)),
        ).exists()
        query = query.filter(or_(
            VendorProfile.business_name.icontains(term, autoescape=True),
            VendorProfile.category.icontains(term, autoescape=True),
            VendorProfile.location.icontains(term, autoescape=True),
            cast(VendorProfile.search_keywords, String).icontains(term, autoescape=True),
            cast(VendorProfile.category_aliases, String).icontains(term, autoescape=True),
            matching_service,
        ))
    query = query.order_by(VendorProfile.listing_priority.desc(), VendorProfile.business_name.asc(), VendorProfile.user_id)
    if limit is not None:
        query = query.limit(limit)
    return [
        VendorProfilePublicRead(
            user_id=profile.user_id,
            business_name=profile.business_name,
            category=profile.category,
            category_aliases=profile.category_aliases,
            search_keywords=profile.search_keywords,
            contact_email=profile.contact_email,
            contact_phone=profile.contact_phone,
            location=profile.location,
            bio=profile.bio,
            status=profile.status,
            cover_image_url=image_url,
        )
        for profile, image_url in query
    ]


@router.get("/marketplace/{vendor_user_id}", response_model=VendorMarketplaceDetailRead)
def vendor_marketplace_detail(vendor_user_id: UUID, db: Session = Depends(get_db)):
    return serialize_marketplace_detail(db, get_active_provider_profile_or_404(db, vendor_user_id))


@router.get("/marketplace/{vendor_user_id}/portfolio", response_model=list[VendorPortfolioRead])
def vendor_marketplace_portfolio(vendor_user_id: UUID, db: Session = Depends(get_db)):
    get_active_provider_profile_or_404(db, vendor_user_id)
    return db.query(VendorPortfolioItem).filter(VendorPortfolioItem.vendor_user_id == vendor_user_id).order_by(VendorPortfolioItem.created_at.desc()).all()


@router.get("/portal/services", response_model=list[VendorServiceRead])
def list_my_services(current_user: CurrentUser = Depends(require_service_provider), db: Session = Depends(get_db)):
    get_vendor_profile_or_404(db, current_user.id)
    return [serialize_service(item) for item in db.query(VendorService).filter(VendorService.vendor_user_id == current_user.id).order_by(VendorService.sort_order, VendorService.name).all()]


@router.post("/portal/services", response_model=VendorServiceRead)
def create_my_service(payload: VendorServiceCreate, current_user: CurrentUser = Depends(require_service_provider), db: Session = Depends(get_db)):
    get_vendor_profile_or_404(db, current_user.id)
    service = VendorService(vendor_user_id=current_user.id, **payload.model_dump())
    db.add(service)
    write_audit_log(db, "vendor.service_created", actor_user_id=current_user.id)
    db.commit()
    db.refresh(service)
    return serialize_service(service)


@router.patch("/portal/services/{service_id}", response_model=VendorServiceRead)
def update_my_service(service_id: UUID, payload: VendorServiceUpdate, current_user: CurrentUser = Depends(require_service_provider), db: Session = Depends(get_db)):
    service = db.query(VendorService).filter(VendorService.id == service_id, VendorService.vendor_user_id == current_user.id).first()
    if not service:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Service not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(service, field, value)
    service.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(service)
    return serialize_service(service)


@router.delete("/portal/services/{service_id}")
def delete_my_service(service_id: UUID, current_user: CurrentUser = Depends(require_service_provider), db: Session = Depends(get_db)):
    service = db.query(VendorService).filter(VendorService.id == service_id, VendorService.vendor_user_id == current_user.id).first()
    if not service:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Service not found")
    db.delete(service)
    db.commit()
    return {"status": "deleted"}


@router.get("/portal/packages", response_model=list[VendorPackageRead])
def list_my_packages(current_user: CurrentUser = Depends(require_service_provider), db: Session = Depends(get_db)):
    get_vendor_profile_or_404(db, current_user.id)
    return [serialize_package(db, item) for item in db.query(VendorPackage).filter(VendorPackage.vendor_user_id == current_user.id).order_by(VendorPackage.sort_order, VendorPackage.name).all()]


@router.post("/portal/packages", response_model=VendorPackageRead)
def create_my_package(payload: VendorPackageCreate, current_user: CurrentUser = Depends(require_service_provider), db: Session = Depends(get_db)):
    get_vendor_profile_or_404(db, current_user.id)
    package = VendorPackage(vendor_user_id=current_user.id, **payload.model_dump(exclude={"service_ids"}))
    db.add(package)
    db.flush()
    service_ids = set(payload.service_ids)
    owned_services = {row.id for row in db.query(VendorService).filter(VendorService.vendor_user_id == current_user.id, VendorService.id.in_(service_ids)).all()} if service_ids else set()
    if owned_services != service_ids:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Package services must belong to this provider")
    for service_id in service_ids:
        db.add(VendorPackageService(package_id=package.id, service_id=service_id))
    write_audit_log(db, "vendor.package_created", actor_user_id=current_user.id)
    db.commit()
    db.refresh(package)
    return serialize_package(db, package)


@router.patch("/portal/packages/{package_id}", response_model=VendorPackageRead)
def update_my_package(package_id: UUID, payload: VendorPackageUpdate, current_user: CurrentUser = Depends(require_service_provider), db: Session = Depends(get_db)):
    package = db.query(VendorPackage).filter(VendorPackage.id == package_id, VendorPackage.vendor_user_id == current_user.id).first()
    if not package:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Package not found")
    values = payload.model_dump(exclude_unset=True, exclude={"service_ids"})
    for field, value in values.items():
        setattr(package, field, value)
    if payload.service_ids is not None:
        service_ids = set(payload.service_ids)
        owned_services = {row.id for row in db.query(VendorService).filter(VendorService.vendor_user_id == current_user.id, VendorService.id.in_(service_ids)).all()} if service_ids else set()
        if owned_services != service_ids:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Package services must belong to this provider")
        db.query(VendorPackageService).filter(VendorPackageService.package_id == package.id).delete(synchronize_session=False)
        for service_id in service_ids:
            db.add(VendorPackageService(package_id=package.id, service_id=service_id))
    package.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(package)
    return serialize_package(db, package)


@router.delete("/portal/packages/{package_id}")
def delete_my_package(package_id: UUID, current_user: CurrentUser = Depends(require_service_provider), db: Session = Depends(get_db)):
    package = db.query(VendorPackage).filter(VendorPackage.id == package_id, VendorPackage.vendor_user_id == current_user.id).first()
    if not package:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Package not found")
    db.delete(package)
    db.commit()
    return {"status": "deleted"}


@router.get("/portal/enquiries", response_model=list[VendorEnquiryRead])
def list_my_enquiries(current_user: CurrentUser = Depends(require_service_provider), db: Session = Depends(get_db)):
    get_vendor_profile_or_404(db, current_user.id)
    return db.query(VendorEnquiry).filter(VendorEnquiry.vendor_user_id == current_user.id).order_by(VendorEnquiry.created_at.desc()).all()


@router.patch("/portal/enquiries/{enquiry_id}", response_model=VendorEnquiryRead)
def respond_to_enquiry(enquiry_id: UUID, payload: VendorEnquiryResponse, current_user: CurrentUser = Depends(require_service_provider), db: Session = Depends(get_db)):
    enquiry = db.query(VendorEnquiry).filter_by(id=enquiry_id, vendor_user_id=current_user.id).with_for_update().first()
    if not enquiry:
        raise HTTPException(404, "Vendor enquiry not found")
    if enquiry.status not in {"PENDING", "QUOTED"}:
        raise HTTPException(409, "This enquiry is closed to provider changes")
    enquiry.status = payload.status
    enquiry.quote_amount = payload.quote_amount
    enquiry.quote_notes = payload.quote_notes.strip() if payload.quote_notes else None
    enquiry.responded_at = datetime.now(timezone.utc)
    enquiry.updated_at = datetime.now(timezone.utc)
    write_audit_log(db, "vendor.enquiry_responded", actor_user_id=current_user.id, project_id=enquiry.project_id, metadata={"enquiry_id": str(enquiry.id), "status": enquiry.status})
    db.commit()
    db.refresh(enquiry)
    return enquiry


def validate_enquiry_catalogue_selection(db: Session, payload: VendorEnquiryCreate) -> None:
    if settings.uses_remote_supabase_auth and db.get_bind().dialect.name == "postgresql":
        published = db.execute(text("select 1 from public.vendor_profiles_public where user_id = :provider_id"), {"provider_id": payload.vendor_user_id}).scalar()
        if not published:
            raise HTTPException(404, "Vendor profile not found")
    else:
        get_active_provider_profile_or_404(db, payload.vendor_user_id)
    if payload.service_id is not None:
        service = db.query(VendorService).filter(VendorService.id == payload.service_id, VendorService.vendor_user_id == payload.vendor_user_id, VendorService.is_active.is_(True)).first()
        if not service:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Selected service is not available from this provider")
    if payload.package_id is not None:
        package = db.query(VendorPackage).filter(VendorPackage.id == payload.package_id, VendorPackage.vendor_user_id == payload.vendor_user_id, VendorPackage.is_active.is_(True)).first()
        if not package:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Selected package is not available from this provider")


@router.get("/projects/{project_id}/enquiries", response_model=list[VendorEnquiryRead])
def list_project_enquiries(project_id: UUID, membership=Depends(get_project_membership), db: Session = Depends(get_db)):
    require_permission(membership_role(membership), getattr(membership, "permissions_json", None), PROJECT_ADMIN_ROLES, VENDORS_MANAGE_PERMISSION)
    enquiries = db.query(VendorEnquiry).filter(VendorEnquiry.project_id == project_id).order_by(VendorEnquiry.created_at.desc()).all()
    bookings = dict(db.query(VendorBooking.enquiry_id, VendorBooking.id).filter(VendorBooking.project_id == project_id, VendorBooking.enquiry_id.isnot(None)).all())
    return [VendorEnquiryRead.model_validate(item).model_copy(update={"booking_id": bookings.get(item.id)}) for item in enquiries]


def lock_project_quote(db: Session, project_id: UUID, enquiry_id: UUID) -> VendorEnquiry:
    enquiry = db.query(VendorEnquiry).filter_by(project_id=project_id, id=enquiry_id).with_for_update().first()
    if not enquiry:
        raise HTTPException(404, "Quotation not found in this event")
    return enquiry


@router.post("/projects/{project_id}/manual-quotes", response_model=VendorEnquiryRead)
def record_manual_quote(project_id: UUID, payload: ManualSupplierQuote, membership=Depends(get_project_membership), db: Session = Depends(get_db)):
    require_permission(membership_role(membership), getattr(membership, "permissions_json", None), PROJECT_ADMIN_ROLES, VENDORS_MANAGE_PERMISSION)
    supplier = db.query(Vendor).filter_by(project_id=project_id, id=payload.project_vendor_id).with_for_update().first()
    if not supplier:
        raise HTTPException(404, "Supplier not found in this event")
    with trusted_backend_write(db):
        enquiry = VendorEnquiry(project_id=project_id, project_vendor_id=supplier.id, vendor_user_id=None,
                                requested_by=membership.user_id, subject=payload.subject.strip(),
                                message="Quotation recorded by the event team.", status="PENDING")
        db.add(enquiry)
        db.flush()
        enquiry.status = "QUOTED"
        enquiry.quote_amount = payload.quote_amount
        enquiry.quote_currency = payload.quote_currency
        enquiry.quote_notes = payload.quote_notes
        enquiry.responded_at = datetime.now(timezone.utc)
        write_audit_log(db, "vendor.manual_quote_recorded", actor_user_id=membership.user_id, project_id=project_id, metadata={"enquiry_id": str(enquiry.id)})
        db.flush()
        result = VendorEnquiryRead.model_validate(enquiry)
        db.commit()
    return result


@router.post("/projects/{project_id}/enquiries/{enquiry_id}/approve", response_model=VendorEnquiryRead)
def approve_project_quote(project_id: UUID, enquiry_id: UUID, payload: VendorQuoteApproval, membership=Depends(get_project_membership), db: Session = Depends(get_db)):
    require_role(membership_role(membership), PROJECT_ADMIN_ROLES)
    enquiry = lock_project_quote(db, project_id, enquiry_id)
    if (enquiry.quote_amount, enquiry.quote_currency, enquiry.quote_notes) != (payload.quote_amount, payload.quote_currency, payload.quote_notes):
        raise HTTPException(409, "The quotation changed. Reload and review the current terms before approving.")
    if enquiry.approved_at is not None:
        return enquiry
    if enquiry.status != "QUOTED":
        raise HTTPException(409, "Only a submitted quotation can be approved")
    with trusted_backend_write(db):
        enquiry.status = "ACCEPTED"
        enquiry.approved_at = enquiry.updated_at = datetime.now(timezone.utc)
        enquiry.approved_by = membership.user_id
        write_audit_log(db, "vendor.quote_approved", actor_user_id=membership.user_id, project_id=project_id, metadata={"enquiry_id": str(enquiry.id)})
        db.flush()
        db.commit()
    db.refresh(enquiry)
    return enquiry


@router.post("/projects/{project_id}/enquiries/{enquiry_id}/confirm", response_model=VendorQuoteConfirmation)
def confirm_project_quote(project_id: UUID, enquiry_id: UUID, membership=Depends(get_project_membership), db: Session = Depends(get_db)):
    require_role(membership_role(membership), PROJECT_ADMIN_ROLES)
    require_budget_manager(membership)
    enquiry = lock_project_quote(db, project_id, enquiry_id)
    if enquiry.approved_at is None or enquiry.status != "ACCEPTED" or enquiry.quote_amount is None:
        raise HTTPException(409, "Approve the quotation before confirming the booking")
    booking = db.query(VendorBooking).filter_by(project_id=project_id, enquiry_id=enquiry_id).first()
    if booking:
        item = db.query(ProjectBudgetItem).filter_by(project_id=project_id, booking_id=booking.id).first()
        if not item:
            raise HTTPException(409, "This booking is missing its budget commitment. Contact the event owner.")
        return VendorQuoteConfirmation(booking_id=booking.id, budget_item_id=item.id)
    supplier = (db.query(Vendor).filter_by(project_id=project_id, id=enquiry.project_vendor_id).with_for_update().first()
                if enquiry.project_vendor_id else
                db.query(Vendor).filter_by(project_id=project_id, provider_user_id=enquiry.vendor_user_id).with_for_update().first())
    if not supplier:
        raise HTTPException(409, "Save this provider to the event shortlist before confirming their booking")
    with trusted_backend_write(db):
        booking = VendorBooking(project_id=project_id, vendor_user_id=enquiry.vendor_user_id, project_vendor_id=enquiry.project_vendor_id, enquiry_id=enquiry.id, requested_by=membership.user_id, status="booked")
        db.add(booking)
        db.flush()
        item = create_budget_item(db, project_id, ProjectBudgetItemCreate(
            name=enquiry.subject, category=supplier.category, vendor_id=supplier.id, currency=enquiry.quote_currency,
            planned_amount=enquiry.quote_amount, committed_amount=enquiry.quote_amount, status="COMMITTED",
        ), created_by_user_id=membership.user_id)
        item.booking_id = booking.id
        result = VendorQuoteConfirmation(booking_id=booking.id, budget_item_id=item.id)
        write_audit_log(db, "vendor.quote_booking_confirmed", actor_user_id=membership.user_id, project_id=project_id, metadata={"enquiry_id": str(enquiry.id), "booking_id": str(booking.id), "budget_item_id": str(item.id)})
        db.flush()
        db.commit()
    return result


@router.post("/projects/{project_id}/enquiries", response_model=VendorEnquiryRead)
def create_project_enquiry(
    project_id: UUID,
    payload: VendorEnquiryCreate,
    current_user: CurrentUser = Depends(get_current_user),
    membership=Depends(get_project_membership),
    db: Session = Depends(get_db),
):
    require_permission(membership_role(membership), getattr(membership, "permissions_json", None), PROJECT_ADMIN_ROLES, VENDORS_MANAGE_PERMISSION)
    validate_enquiry_catalogue_selection(db, payload)
    enquiry = VendorEnquiry(
        project_id=project_id,
        vendor_user_id=payload.vendor_user_id,
        requested_by=current_user.id,
        service_id=payload.service_id,
        package_id=payload.package_id,
        subject=payload.subject.strip(),
        message=payload.message.strip(),
    )
    db.add(enquiry)
    write_audit_log(db, "vendor.enquiry_created", actor_user_id=current_user.id, project_id=project_id, metadata={"vendor_user_id": str(payload.vendor_user_id)})
    db.commit()
    db.refresh(enquiry)
    return enquiry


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
