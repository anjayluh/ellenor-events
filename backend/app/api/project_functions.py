from datetime import date, datetime, timedelta, timezone
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.dependencies import get_project_membership, membership_role
from app.api.project_guests import require_guest_manager
from app.core.permissions import PROJECT_ADMIN_ROLES, require_role
from app.db.session import get_db
from app.models.project_function import ProjectFunction, ProjectFunctionGuest
from app.models.project_guest import ProjectGuest

router = APIRouter()


class FunctionDetails(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    name: str = Field(min_length=1, max_length=160)
    function_type: str = Field(min_length=1, max_length=80)
    event_date: date | None = None
    starts_at: AwareDatetime | None = None
    ends_at: AwareDatetime | None = None
    venue: str | None = Field(default=None, max_length=240)
    position: int = Field(default=0, ge=0, le=10000)

    @model_validator(mode="after")
    def check_schedule(self):
        if self.ends_at and (not self.starts_at or self.ends_at < self.starts_at):
            raise ValueError("The function must end after it begins.")
        if self.starts_at:
            self.event_date = self.starts_at.astimezone(timezone(timedelta(hours=3))).date()
        return self


class FunctionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    function_type: str
    event_date: date | None
    starts_at: datetime | None
    ends_at: datetime | None
    venue: str | None
    position: int


class AssignmentUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    prepared: bool = False
    attendance_status: Literal["NOT_RECORDED", "ATTENDED", "ABSENT"] = "NOT_RECORDED"
    requirements: str | None = Field(default=None, max_length=500)


class AssignmentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    guest_id: UUID
    invitation_status: str
    rsvp_status: str
    attendance_status: str
    requirements: str | None
    responded_at: datetime | None


def find_function(db: Session, project_id: UUID, function_id: UUID) -> ProjectFunction:
    item = db.get(ProjectFunction, function_id)
    if not item or item.project_id != project_id:
        raise HTTPException(404, "Function not found in this event.")
    return item


def find_guest(db: Session, project_id: UUID, guest_id: UUID, *, lock: bool = False) -> ProjectGuest:
    query = db.query(ProjectGuest).filter_by(id=guest_id, project_id=project_id)
    guest = (query.with_for_update() if lock else query).first()
    if not guest:
        raise HTTPException(404, "Guest not found in this event.")
    return guest


@router.get("", response_model=list[FunctionRead])
def list_functions(project_id: UUID, membership=Depends(get_project_membership), db: Session = Depends(get_db)):
    return db.query(ProjectFunction).filter_by(project_id=project_id).order_by(
        ProjectFunction.position, ProjectFunction.event_date.asc().nulls_last(), ProjectFunction.starts_at.asc().nulls_last(), ProjectFunction.id,
    ).all()


@router.post("", response_model=FunctionRead, status_code=201)
def create_function(project_id: UUID, payload: FunctionDetails, membership=Depends(get_project_membership), db: Session = Depends(get_db)):
    require_role(membership_role(membership), PROJECT_ADMIN_ROLES)
    item = ProjectFunction(project_id=project_id, **payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.put("/{function_id}", response_model=FunctionRead)
def update_function(project_id: UUID, function_id: UUID, payload: FunctionDetails, membership=Depends(get_project_membership), db: Session = Depends(get_db)):
    require_role(membership_role(membership), PROJECT_ADMIN_ROLES)
    item = find_function(db, project_id, function_id)
    for field, value in payload.model_dump().items():
        setattr(item, field, value)
    db.commit()
    db.refresh(item)
    return item


@router.get("/guest-counts")
def guest_counts(project_id: UUID, membership=Depends(get_project_membership), db: Session = Depends(get_db)):
    require_guest_manager(membership)
    rows = db.query(
        ProjectFunctionGuest.function_id, ProjectFunctionGuest.rsvp_status, func.count(),
    ).filter_by(project_id=project_id).group_by(ProjectFunctionGuest.function_id, ProjectFunctionGuest.rsvp_status).all()
    counts: dict[UUID, dict[str, int]] = {}
    for function_id, response, quantity in rows:
        counts.setdefault(function_id, {"PENDING": 0, "ATTENDING": 0, "DECLINED": 0})[response] = quantity
    return {
        "unique_guests": db.query(func.count(ProjectGuest.id)).filter(ProjectGuest.project_id == project_id).scalar(),
        "functions": counts,
    }


@router.get("/{function_id}/guests", response_model=list[AssignmentRead])
def list_assignments(project_id: UUID, function_id: UUID, membership=Depends(get_project_membership), db: Session = Depends(get_db)):
    require_guest_manager(membership)
    find_function(db, project_id, function_id)
    return db.query(ProjectFunctionGuest).filter_by(project_id=project_id, function_id=function_id).all()


@router.put("/{function_id}/guests/{guest_id}", response_model=AssignmentRead)
def save_assignment(project_id: UUID, function_id: UUID, guest_id: UUID, payload: AssignmentUpdate, membership=Depends(get_project_membership), db: Session = Depends(get_db)):
    require_guest_manager(membership)
    find_function(db, project_id, function_id)
    find_guest(db, project_id, guest_id, lock=True)
    assignment = db.get(ProjectFunctionGuest, (function_id, guest_id))
    if not assignment:
        assignment = ProjectFunctionGuest(project_id=project_id, function_id=function_id, guest_id=guest_id)
        db.add(assignment)
    if assignment.invitation_status != "SENT":
        assignment.invitation_status = "PREPARED" if payload.prepared else "INVITED"
    assignment.attendance_status = payload.attendance_status
    assignment.requirements = payload.requirements
    db.commit()
    db.refresh(assignment)
    return assignment


@router.delete("/{function_id}/guests/{guest_id}")
def remove_assignment(project_id: UUID, function_id: UUID, guest_id: UUID, membership=Depends(get_project_membership), db: Session = Depends(get_db)):
    require_guest_manager(membership)
    find_function(db, project_id, function_id)
    find_guest(db, project_id, guest_id, lock=True)
    item = db.get(ProjectFunctionGuest, (function_id, guest_id))
    if item:
        if item.invitation_status == "SENT" or item.attendance_status != "NOT_RECORDED" or item.rsvp_status != "PENDING":
            raise HTTPException(409, "This assignment has invitation or attendance history and cannot be removed.")
        db.delete(item)
        db.commit()
    return {"status": "removed"}
