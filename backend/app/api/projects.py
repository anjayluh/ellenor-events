from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.exc import ProgrammingError
from sqlalchemy.orm import Session

from app.api.dependencies import CurrentUser, get_current_user, get_project_membership, membership_role, trusted_backend_write
from app.core.config import settings
from app.core.permissions import PROJECT_ADMIN_ROLES, PROJECT_OWNER_ROLES, normalize_permissions, require_role
from app.db.session import get_db
from app.models.project import Project
from app.models.project_member import ProjectMember
from app.models.project_settings import ProjectSettings
from app.models.user import User
from app.schemas.project import ProjectCreate, ProjectRead, ProjectSettingsRead, ProjectSettingsUpdate, ProjectUpdate
from app.services.audit_service import write_audit_log
from app.services.customer_account_service import create_project_for_account

router = APIRouter()


def get_project_or_404(db: Session, project_id: UUID) -> Project:
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    return project


def get_or_create_settings(db: Session, project_id: UUID) -> ProjectSettings:
    settings = db.query(ProjectSettings).filter(ProjectSettings.project_id == project_id).first()
    if settings:
        return settings
    settings = ProjectSettings(project_id=project_id)
    db.add(settings)
    db.flush()
    return settings


def serialize_project(project: Project, membership: ProjectMember | None = None) -> ProjectRead:
    return ProjectRead(
        id=project.id,
        type=project.type,
        title=project.title,
        customer_account_id=project.customer_account_id,
        owner_user_id=project.owner_user_id,
        partner_user_id=project.partner_user_id,
        event_date=project.event_date,
        status=project.status,
        role=membership.role if membership else None,
        budget_visibility_mode=membership.budget_visibility_mode if membership else None,
        permissions=sorted(normalize_permissions(getattr(membership, "permissions_json", None))) if membership else [],
    )


@router.get("", response_model=list[ProjectRead])
def list_projects(current_user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(Project, ProjectMember)
        .join(ProjectMember, ProjectMember.project_id == Project.id)
        .filter(ProjectMember.user_id == current_user.id)
        .all()
    )
    return [serialize_project(project, membership) for project, membership in rows]


@router.post("", response_model=ProjectRead)
def create_project(payload: ProjectCreate, current_user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    if getattr(current_user, "account_type", "EVENT_OWNER") != "EVENT_OWNER":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Service provider accounts cannot create event-owner workspaces.")
    if settings.uses_remote_supabase_auth and db.get_bind().dialect.name == "postgresql":
        try:
            with trusted_backend_write(db):
                if settings.billing_mode == "disabled":
                    owner = db.query(User).filter(User.id == current_user.id).first()
                    project, membership = create_project_for_account(db, owner=owner, payload=payload)
                    write_audit_log(db, "project.created", actor_user_id=current_user.id, project_id=project.id)
                    db.commit()
                    db.refresh(project)
                    return serialize_project(project, membership)
                project_id = db.execute(
                    text(
                        """
                        select public.create_project_with_owner(
                            :project_type,
                            :project_title,
                            :owner_user_id,
                            :partner_user_id,
                            :event_date
                        )
                        """
                    ),
                    {
                        "project_type": payload.type.value,
                        "project_title": payload.title,
                        "owner_user_id": str(current_user.id),
                        "partner_user_id": str(payload.partner_user_id) if payload.partner_user_id else None,
                        "event_date": payload.event_date,
                    },
                ).scalar_one()
        except ProgrammingError as exc:
            if "No active events entitlement is available" in str(exc):
                db.rollback()
                raise HTTPException(
                    status_code=status.HTTP_402_PAYMENT_REQUIRED,
                    detail={
                        "code": "EVENT_ENTITLEMENT_REQUIRED",
                        "message": "Choose an active Ellenor Events package before creating a new event.",
                    },
                ) from exc
            raise
        write_audit_log(db, "project.created", actor_user_id=current_user.id, project_id=project_id)
        db.commit()
        project = get_project_or_404(db, project_id)
        membership = (
            db.query(ProjectMember)
            .filter(ProjectMember.project_id == project.id, ProjectMember.user_id == current_user.id)
            .first()
        )
        return serialize_project(project, membership)

    owner = db.query(User).filter(User.id == current_user.id).first()
    project, membership = create_project_for_account(db, owner=owner, payload=payload)
    write_audit_log(db, "project.created", actor_user_id=current_user.id, project_id=project.id)
    db.commit()
    db.refresh(project)
    return serialize_project(project, membership)


@router.get("/{project_id}", response_model=ProjectRead)
def get_project(project_id: UUID, membership=Depends(get_project_membership), db: Session = Depends(get_db)):
    return serialize_project(get_project_or_404(db, project_id), membership)


@router.patch("/{project_id}", response_model=ProjectRead)
def update_project(project_id: UUID, payload: ProjectUpdate, membership=Depends(get_project_membership), db: Session = Depends(get_db)):
    require_role(membership_role(membership), PROJECT_ADMIN_ROLES)
    project = get_project_or_404(db, project_id)
    if payload.type is not None and "linked" in (str(project.type), str(payload.type)) and str(project.type) != str(payload.type):
        raise HTTPException(status_code=422, detail="Linked event types cannot be changed")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(project, field, value)
    write_audit_log(db, "project.updated", actor_user_id=membership.user_id, project_id=project_id)
    db.commit()
    db.refresh(project)
    return serialize_project(project, membership)


@router.post("/{project_id}/archive", response_model=ProjectRead)
def archive_project(project_id: UUID, membership=Depends(get_project_membership), db: Session = Depends(get_db)):
    require_role(membership_role(membership), PROJECT_OWNER_ROLES)
    project = get_project_or_404(db, project_id)
    project.status = "archived"
    write_audit_log(db, "project.archived", actor_user_id=membership.user_id, project_id=project_id)
    db.commit()
    db.refresh(project)
    return serialize_project(project, membership)


@router.post("/{project_id}/restore", response_model=ProjectRead)
def restore_project(project_id: UUID, membership=Depends(get_project_membership), db: Session = Depends(get_db)):
    require_role(membership_role(membership), PROJECT_OWNER_ROLES)
    project = get_project_or_404(db, project_id)
    project.status = "active"
    write_audit_log(db, "project.restored", actor_user_id=membership.user_id, project_id=project_id)
    db.commit()
    db.refresh(project)
    return serialize_project(project, membership)


@router.get("/{project_id}/settings", response_model=ProjectSettingsRead)
def get_project_settings(project_id: UUID, membership=Depends(get_project_membership), db: Session = Depends(get_db)):
    return get_or_create_settings(db, project_id)


@router.patch("/{project_id}/settings", response_model=ProjectSettingsRead)
def update_project_settings(project_id: UUID, payload: ProjectSettingsUpdate, membership=Depends(get_project_membership), db: Session = Depends(get_db)):
    require_role(membership_role(membership), PROJECT_ADMIN_ROLES)
    settings = get_or_create_settings(db, project_id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(settings, field, value)
    write_audit_log(db, "project.settings_updated", actor_user_id=membership.user_id, project_id=project_id)
    db.commit()
    db.refresh(settings)
    return settings
