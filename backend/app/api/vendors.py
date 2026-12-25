from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.dependencies import get_project_membership, membership_role
from app.api.vendor_portal import get_active_provider_profile_or_404
from app.core.config import settings
from app.core.permissions import PROJECT_ADMIN_ROLES, VENDORS_MANAGE_PERMISSION, require_permission
from app.db.session import get_db
from app.models.project_function import ProjectFunction
from app.models.vendor import SupplierClaimInvite, SupplierIdentity, Vendor, VendorFunction, VendorSpace
from app.schemas.vendor import VendorSpaceCreate, VendorSpaceRead
from app.schemas.vendor import SupplierAliasUpdate, SupplierDirectoryEntry, SupplierInviteRequest, SupplierMatch, VendorCreate, VendorFunctionSelection, VendorRead, VendorSummary, VendorUpdate
from app.services.audit_service import write_audit_log
from app.services.supplier_matching import supplier_matches
from app.services.supplier_directory import create_directory_entry, directory_entry, find_directory_matches, is_account_member, lock_directory
from app.services.supplier_claims import send_supplier_claim
from app.api.dependencies import trusted_backend_write
from app.services.project_vendor_service import (
    assert_vendor_can_be_deleted,
    create_project_vendor,
    get_project_vendor_or_404,
    list_project_vendors,
    normalize_category,
    project_or_404,
    serialize_vendor,
    update_project_vendor,
    vendor_summary,
)

router = APIRouter()
VENDOR_WRITE_ROLES = PROJECT_ADMIN_ROLES


def require_vendor_manager(membership):
    require_permission(membership_role(membership), getattr(membership, "permissions_json", None), VENDOR_WRITE_ROLES, VENDORS_MANAGE_PERMISSION)


@router.get("/{vendor_id}/spaces", response_model=list[VendorSpaceRead])
def list_vendor_spaces(project_id: UUID, vendor_id: UUID, membership=Depends(get_project_membership), db: Session = Depends(get_db)):
    get_project_vendor_or_404(db, project_id, vendor_id)
    return db.query(VendorSpace).filter_by(project_id=project_id, vendor_id=vendor_id).order_by(VendorSpace.name).all()


def save_vendor_space(project_id, vendor_id, payload, membership, db, space_id=None):
    require_vendor_manager(membership)
    vendor = get_project_vendor_or_404(db, project_id, vendor_id)
    if vendor.category != "VENUE":
        raise HTTPException(422, "Only venue suppliers can have bookable spaces")
    with trusted_backend_write(db):
        space = db.query(VendorSpace).filter_by(project_id=project_id, vendor_id=vendor_id, id=space_id).first() if space_id else None
        if space_id and not space:
            raise HTTPException(404, "Venue space not found")
        name = payload.name.strip()
        if len(name) < 2:
            raise HTTPException(422, "Enter a space name")
        duplicate = db.query(VendorSpace).filter_by(project_id=project_id, vendor_id=vendor_id).all()
        from app.services.supplier_matching import normalized_name
        if any(item.id != space_id and normalized_name(item.name) == normalized_name(name) for item in duplicate):
            raise HTTPException(409, "A space with this name already exists for this venue")
        if not space:
            space = VendorSpace(project_id=project_id, vendor_id=vendor_id)
            db.add(space)
        space.name, space.description, space.capacity = name, payload.description, payload.capacity
        db.flush()
        write_audit_log(db, "vendor.space_saved", actor_user_id=membership.user_id, project_id=project_id, metadata={"space_id": str(space.id)})
        result = VendorSpaceRead.model_validate(space)
        db.commit()
    return result


@router.post("/{vendor_id}/spaces", response_model=VendorSpaceRead)
def create_vendor_space(project_id: UUID, vendor_id: UUID, payload: VendorSpaceCreate, membership=Depends(get_project_membership), db: Session = Depends(get_db)):
    return save_vendor_space(project_id, vendor_id, payload, membership, db)


@router.patch("/{vendor_id}/spaces/{space_id}", response_model=VendorSpaceRead)
def update_vendor_space(project_id: UUID, vendor_id: UUID, space_id: UUID, payload: VendorSpaceCreate, membership=Depends(get_project_membership), db: Session = Depends(get_db)):
    return save_vendor_space(project_id, vendor_id, payload, membership, db, space_id)


@router.delete("/{vendor_id}/spaces/{space_id}")
def delete_vendor_space(project_id: UUID, vendor_id: UUID, space_id: UUID, membership=Depends(get_project_membership), db: Session = Depends(get_db)):
    require_vendor_manager(membership)
    get_project_vendor_or_404(db, project_id, vendor_id)
    with trusted_backend_write(db):
        space = db.query(VendorSpace).filter_by(project_id=project_id, vendor_id=vendor_id, id=space_id).first()
        if not space:
            raise HTTPException(404, "Venue space not found")
        db.delete(space)
        write_audit_log(db, "vendor.space_deleted", actor_user_id=membership.user_id, project_id=project_id, metadata={"space_id": str(space_id)})
        db.flush()
        db.commit()
    return {"status": "deleted"}


@router.get("", response_model=list[VendorRead])
def list_vendors(
    project_id: UUID,
    search: str | None = None,
    category: str | None = None,
    status_filter: str | None = Query(default=None, alias="status"),
    payment_status: str | None = None,
    outstanding: bool | None = None,
    limit: int = Query(default=100, ge=1, le=250),
    offset: int = Query(default=0, ge=0),
    membership=Depends(get_project_membership),
    db: Session = Depends(get_db),
):
    return [
        serialize_vendor(db, vendor)
        for vendor in list_project_vendors(
            db,
            project_id,
            search=search,
            category=category,
            status_filter=status_filter,
            payment_status=payment_status,
            outstanding=outstanding,
            limit=limit,
            offset=offset,
        )
    ]


@router.get("/summary", response_model=VendorSummary)
def get_vendor_summary(project_id: UUID, membership=Depends(get_project_membership), db: Session = Depends(get_db)):
    project = project_or_404(db, project_id)
    return vendor_summary(db, project)


@router.get("/supplier-directory", response_model=list[SupplierDirectoryEntry])
def list_supplier_directory(project_id: UUID, q: str = Query(default="", max_length=120), membership=Depends(get_project_membership), db: Session = Depends(get_db)):
    project = project_or_404(db, project_id)
    if not is_account_member(db, project, membership.user_id):
        raise HTTPException(403, "The account supplier directory is not available to this member")
    from app.services.supplier_matching import normalized_name
    term = normalized_name(q)
    entries = db.query(SupplierIdentity).filter_by(customer_account_id=project.customer_account_id, merged_into_id=None).order_by(SupplierIdentity.name).all()
    return [entry for entry in entries if not term or any(term in normalized_name(value) for value in [entry.name, entry.category, *(entry.aliases or [])])][:100]


@router.put("/supplier-directory/{identity_id}/aliases", response_model=SupplierDirectoryEntry)
def update_supplier_aliases(project_id: UUID, identity_id: UUID, payload: SupplierAliasUpdate, membership=Depends(get_project_membership), db: Session = Depends(get_db)):
    require_vendor_manager(membership)
    project = project_or_404(db, project_id)
    identity = directory_entry(db, project, identity_id, membership.user_id)
    lock_directory(db, project)
    with trusted_backend_write(db):
        identity.aliases = payload.aliases
        write_audit_log(db, "supplier.aliases_updated", actor_user_id=membership.user_id, project_id=project_id, metadata={"supplier_identity_id": str(identity.id)})
        db.flush()
    db.commit()
    return identity


@router.post("/{vendor_id}/claim-invite")
def invite_supplier_to_claim(project_id: UUID, vendor_id: UUID, payload: SupplierInviteRequest, membership=Depends(get_project_membership), db: Session = Depends(get_db)):
    require_vendor_manager(membership)
    project = project_or_404(db, project_id)
    if not is_account_member(db, project, membership.user_id):
        raise HTTPException(403, "Account membership is required to invite a supplier.")
    vendor = get_project_vendor_or_404(db, project_id, vendor_id)
    if not vendor.supplier_identity_id and not vendor.provider_user_id:
        lock_directory(db, project)
        if find_directory_matches(db, project, vendor.name):
            raise HTTPException(409, "A matching account business exists. Review its identity before inviting.")
        identity = create_directory_entry(db, project, vendor.name, vendor.category)
        vendor.supplier_identity_id = identity.id
        write_audit_log(db, "supplier.identity_created", actor_user_id=membership.user_id, project_id=project_id,
                        metadata={"supplier_identity_id": str(identity.id), "vendor_id": str(vendor.id)})
        db.flush()
    send_supplier_claim(db, project, vendor, membership.user_id, str(payload.email))
    return {"status": "sent"}


@router.post("/matches", response_model=list[SupplierMatch])
def review_supplier_matches(project_id: UUID, payload: VendorCreate, membership=Depends(get_project_membership), db: Session = Depends(get_db)):
    require_vendor_manager(membership)
    return supplier_matches(db, project_id, payload)


@router.post("", response_model=VendorRead)
def create_vendor(project_id: UUID, payload: VendorCreate, membership=Depends(get_project_membership), db: Session = Depends(get_db)):
    require_vendor_manager(membership)
    project = project_or_404(db, project_id, lock=True)
    account_member = is_account_member(db, project, membership.user_id)
    if account_member:
        lock_directory(db, project)
    identity = None
    if payload.supplier_identity_id:
        identity = directory_entry(db, project, payload.supplier_identity_id, membership.user_id)
        existing = db.query(Vendor).filter_by(project_id=project_id, supplier_identity_id=identity.id).first()
        if not existing and identity.provider_user_id:
            existing = db.query(Vendor).filter_by(project_id=project_id, provider_user_id=identity.provider_user_id).first()
            if existing:
                existing.supplier_identity_id = identity.id
                db.commit()
        if existing:
            return serialize_vendor(db, existing, include_budget_items=True)
        payload = payload.model_copy(update={"name": identity.name, "category": identity.category})
    elif account_member and find_directory_matches(db, project, payload.name) and not payload.create_distinct_identity:
        raise HTTPException(409, "A matching business is in the account supplier directory. Reuse it or confirm this is a distinct business.")
    if {match.id for match in supplier_matches(db, project_id, payload)} - set(payload.reviewed_match_ids):
        raise HTTPException(409, "Review the matching suppliers before adding a new record.")
    vendor = create_project_vendor(db, project, payload)
    if account_member:
        if identity is None:
            identity = create_directory_entry(db, project, vendor.name, vendor.category)
        vendor.supplier_identity_id = identity.id
        vendor.provider_user_id = identity.provider_user_id
    write_audit_log(db, "vendor.created", actor_user_id=membership.user_id, project_id=project_id, metadata={"vendor_id": str(vendor.id)})
    db.commit()
    db.refresh(vendor)
    return serialize_vendor(db, vendor, include_budget_items=True)


@router.get("/{vendor_id}", response_model=VendorRead)
def get_vendor(project_id: UUID, vendor_id: UUID, membership=Depends(get_project_membership), db: Session = Depends(get_db)):
    return serialize_vendor(db, get_project_vendor_or_404(db, project_id, vendor_id), include_budget_items=True)


@router.put("/marketplace/{provider_id}", response_model=VendorRead)
def shortlist_provider(project_id: UUID, provider_id: UUID, membership=Depends(get_project_membership), db: Session = Depends(get_db)):
    require_vendor_manager(membership)
    project = project_or_404(db, project_id, lock=True)
    existing = db.query(Vendor).filter_by(project_id=project_id, provider_user_id=provider_id).first()
    if existing:
        if not existing.supplier_identity_id and is_account_member(db, project, membership.user_id):
            lock_directory(db, project)
            identity = db.query(SupplierIdentity).filter_by(customer_account_id=project.customer_account_id, provider_user_id=provider_id).first()
            if identity is None:
                identity = create_directory_entry(db, project, existing.name, existing.category, provider_id)
            existing.supplier_identity_id = identity.id
            db.commit()
        return serialize_vendor(db, existing)
    if settings.uses_remote_supabase_auth and db.get_bind().dialect.name == "postgresql":
        profile = db.execute(text(
            "select business_name, category from public.vendor_profiles_public where user_id = :provider_id"
        ), {"provider_id": provider_id}).one_or_none()
        if profile is None:
            raise HTTPException(404, "Vendor profile not found")
    else:
        profile = get_active_provider_profile_or_404(db, provider_id)
    try:
        category = normalize_category(profile.category)
    except HTTPException:
        category = "OTHER"
    vendor = create_project_vendor(db, project, VendorCreate(name=profile.business_name.strip()[:160], category=category, status="SHORTLISTED"))
    vendor.provider_user_id = provider_id
    if is_account_member(db, project, membership.user_id):
        lock_directory(db, project)
        identity = db.query(SupplierIdentity).filter_by(customer_account_id=project.customer_account_id, provider_user_id=provider_id).first()
        if identity is None:
            identity = create_directory_entry(db, project, vendor.name, vendor.category, provider_id)
        vendor.supplier_identity_id = identity.id
    write_audit_log(db, "vendor.shortlisted", actor_user_id=membership.user_id, project_id=project_id, metadata={"vendor_id": str(vendor.id)})
    db.commit()
    db.refresh(vendor)
    return serialize_vendor(db, vendor)


@router.get("/{vendor_id}/functions", response_model=VendorFunctionSelection)
def vendor_functions(project_id: UUID, vendor_id: UUID, membership=Depends(get_project_membership), db: Session = Depends(get_db)):
    get_project_vendor_or_404(db, project_id, vendor_id)
    ids = db.query(VendorFunction.function_id).filter_by(project_id=project_id, vendor_id=vendor_id).order_by(VendorFunction.function_id).all()
    return VendorFunctionSelection(function_ids=[row.function_id for row in ids])


@router.put("/{vendor_id}/functions", response_model=VendorFunctionSelection)
def set_vendor_functions(project_id: UUID, vendor_id: UUID, payload: VendorFunctionSelection, membership=Depends(get_project_membership), db: Session = Depends(get_db)):
    require_vendor_manager(membership)
    vendor = db.query(Vendor).filter_by(project_id=project_id, id=vendor_id).with_for_update().first()
    if not vendor:
        raise HTTPException(404, "Vendor not found in this event")
    selected = set(payload.function_ids)
    available = db.query(ProjectFunction.id).filter(ProjectFunction.project_id == project_id, ProjectFunction.id.in_(selected)).count()
    if available != len(selected):
        raise HTTPException(404, "One or more functions were not found in this event")
    associations = db.query(VendorFunction).filter_by(project_id=project_id, vendor_id=vendor_id).all()
    current = {record.function_id for record in associations}
    for record in associations:
        if record.function_id not in selected:
            db.delete(record)
    db.add_all(VendorFunction(project_id=project_id, vendor_id=vendor_id, function_id=function_id) for function_id in selected - current)
    db.commit()
    return VendorFunctionSelection(function_ids=sorted(selected))


@router.patch("/{vendor_id}", response_model=VendorRead)
def update_vendor(project_id: UUID, vendor_id: UUID, payload: VendorUpdate, membership=Depends(get_project_membership), db: Session = Depends(get_db)):
    require_vendor_manager(membership)
    vendor = get_project_vendor_or_404(db, project_id, vendor_id)
    update_project_vendor(db, vendor, payload)
    write_audit_log(db, "vendor.updated", actor_user_id=membership.user_id, project_id=project_id, metadata={"vendor_id": str(vendor_id)})
    db.commit()
    db.refresh(vendor)
    return serialize_vendor(db, vendor, include_budget_items=True)


@router.delete("/{vendor_id}")
def delete_vendor(project_id: UUID, vendor_id: UUID, membership=Depends(get_project_membership), db: Session = Depends(get_db)):
    require_vendor_manager(membership)
    vendor = get_project_vendor_or_404(db, project_id, vendor_id)
    assert_vendor_can_be_deleted(db, vendor)
    with trusted_backend_write(db):
        if db.query(SupplierClaimInvite).filter_by(project_id=project_id, vendor_id=vendor_id).first():
            raise HTTPException(409, "This supplier has invitation history and cannot be deleted.")
    db.delete(vendor)
    write_audit_log(db, "vendor.deleted", actor_user_id=membership.user_id, project_id=project_id, metadata={"vendor_id": str(vendor_id)})
    db.commit()
    return {"status": "deleted"}
