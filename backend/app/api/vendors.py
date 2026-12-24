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
from app.models.vendor import Vendor, VendorFunction
from app.schemas.vendor import VendorCreate, VendorFunctionSelection, VendorRead, VendorSummary, VendorUpdate
from app.services.audit_service import write_audit_log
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


@router.post("", response_model=VendorRead)
def create_vendor(project_id: UUID, payload: VendorCreate, membership=Depends(get_project_membership), db: Session = Depends(get_db)):
    require_vendor_manager(membership)
    project = project_or_404(db, project_id, lock=True)
    vendor = create_project_vendor(db, project, payload)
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
    db.delete(vendor)
    write_audit_log(db, "vendor.deleted", actor_user_id=membership.user_id, project_id=project_id, metadata={"vendor_id": str(vendor_id)})
    db.commit()
    return {"status": "deleted"}
