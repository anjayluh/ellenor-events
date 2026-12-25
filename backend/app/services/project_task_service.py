from datetime import date, datetime, timedelta, timezone
from uuid import UUID
from zoneinfo import ZoneInfo

from fastapi import HTTPException, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.permissions import PROJECT_ADMIN_ROLES, TASKS_MANAGE_PERMISSION, ProjectRole, has_permission
from app.models.project_member import ProjectMember
from app.services.project_function_service import validate_function
from app.models.task import Task
from app.models.meeting import Meeting
from app.models.user import User
from app.schemas.task import TaskAssigneeRead, TaskCreate, TaskRead, TaskSummary, TaskUpdate

ASSIGNED_STATUS_ONLY_FIELDS = {"status"}
CLOSED_TASK_STATUSES = {"DONE", "CANCELLED"}
EVENT_TIMEZONE = ZoneInfo("Africa/Kampala")


def clean_optional(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    return cleaned or None


def today_event_date() -> date:
    return datetime.now(EVENT_TIMEZONE).date()


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def is_closed(task_status: str) -> bool:
    return task_status in CLOSED_TASK_STATUSES


def is_due_today(due_date: date | None, task_status: str) -> bool:
    return bool(due_date and due_date == today_event_date() and not is_closed(task_status))


def is_due_soon(due_date: date | None, task_status: str) -> bool:
    if not due_date or is_closed(task_status):
        return False
    current = today_event_date()
    return current <= due_date <= current + timedelta(days=7)


def is_overdue(due_date: date | None, task_status: str) -> bool:
    return bool(due_date and due_date < today_event_date() and not is_closed(task_status))


def can_manage_tasks(membership: ProjectMember) -> bool:
    role = ProjectRole(membership.role)
    return role in PROJECT_ADMIN_ROLES or has_permission(role, getattr(membership, "permissions_json", None), TASKS_MANAGE_PERMISSION)


def can_assignee_update_status(membership: ProjectMember, task: Task) -> bool:
    role = ProjectRole(membership.role)
    if role in {ProjectRole.FAMILY_VIEWER, ProjectRole.GUEST_VIEWER}:
        return False
    return task.assigned_to == membership.user_id


def require_task_manager(membership: ProjectMember) -> None:
    if can_manage_tasks(membership):
        return
    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient event permissions")


def validate_assignee(db: Session, project_id: UUID, assignee_user_id: UUID | None) -> None:
    if assignee_user_id is None:
        return
    exists = db.query(ProjectMember.id).filter(ProjectMember.project_id == project_id, ProjectMember.user_id == assignee_user_id).first()
    if not exists:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Task assignee must be an event member")


def validate_meeting(db: Session, project_id: UUID, meeting_id: UUID | None) -> None:
    if meeting_id is None:
        return
    exists = db.query(Meeting.id).filter(Meeting.id == meeting_id, Meeting.project_id == project_id).first()
    if not exists:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Task meeting must belong to this event")


def get_task_or_404(db: Session, project_id: UUID, task_id: UUID) -> Task:
    task = db.query(Task).filter(Task.project_id == project_id, Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    return task


def assignee_map(db: Session, tasks: list[Task]) -> dict[UUID, User]:
    assignee_ids = {task.assigned_to for task in tasks if task.assigned_to}
    if not assignee_ids:
        return {}
    return {user.id: user for user in db.query(User).filter(User.id.in_(assignee_ids)).all()}


def serialize_task(task: Task, users: dict[UUID, User] | None = None) -> TaskRead:
    user = users.get(task.assigned_to) if users and task.assigned_to else None
    return TaskRead(
        id=task.id,
        project_id=task.project_id,
        project_vendor_id=task.project_vendor_id,
        function_id=task.function_id,
        meeting_id=task.meeting_id,
        title=task.title,
        description=task.description,
        assigned_to=task.assigned_to,
        assignee_name=user.name if user else None,
        assignee_email=user.email if user else None,
        created_by_user_id=task.created_by_user_id,
        status=task.status,
        priority=task.priority,
        category=task.category,
        due_date=task.due_date,
        completed_at=task.completed_at,
        created_at=task.created_at,
        updated_at=task.updated_at,
        is_overdue=is_overdue(task.due_date, task.status),
        is_due_soon=is_due_soon(task.due_date, task.status),
    )


def list_project_tasks(
    db: Session,
    project_id: UUID,
    *,
    function_id: UUID | None = None,
    project_vendor_id: UUID | None = None,
    current_user_id: UUID,
    search: str | None = None,
    status_filter: str | None = None,
    priority: str | None = None,
    category: str | None = None,
    assignee: UUID | None = None,
    overdue: bool | None = None,
    due_today: bool | None = None,
    due_soon: bool | None = None,
    my_tasks: bool = False,
    limit: int = 100,
    offset: int = 0,
) -> list[Task]:
    query = db.query(Task).filter(Task.project_id == project_id)
    if function_id is not None:
        query = query.filter(Task.function_id == function_id)
    if project_vendor_id is not None:
        query = query.filter(Task.project_vendor_id == project_vendor_id)
    if search:
        pattern = f"%{search.strip()}%"
        query = query.filter(or_(Task.title.ilike(pattern), Task.description.ilike(pattern)))
    if status_filter:
        query = query.filter(Task.status == status_filter)
    if priority:
        query = query.filter(Task.priority == priority)
    if category:
        query = query.filter(Task.category == category)
    if assignee:
        query = query.filter(Task.assigned_to == assignee)
    if my_tasks:
        query = query.filter(Task.assigned_to == current_user_id)
    current = today_event_date()
    if overdue is True:
        query = query.filter(Task.due_date.isnot(None), Task.due_date < current, Task.status.notin_(CLOSED_TASK_STATUSES))
    if due_today is True:
        query = query.filter(Task.due_date == current, Task.status.notin_(CLOSED_TASK_STATUSES))
    if due_soon is True:
        query = query.filter(Task.due_date.isnot(None), Task.due_date >= current, Task.due_date <= current + timedelta(days=7), Task.status.notin_(CLOSED_TASK_STATUSES))
    return query.order_by(Task.due_date.asc().nullslast(), Task.created_at.desc()).offset(max(offset, 0)).limit(min(max(limit, 1), 250)).all()


def create_project_task(db: Session, project_id: UUID, payload: TaskCreate, *, created_by_user_id: UUID) -> Task:
    validate_function(db, project_id, payload.function_id)
    validate_assignee(db, project_id, payload.assigned_to)
    validate_meeting(db, project_id, payload.meeting_id)
    if payload.project_vendor_id:
        from app.models.vendor import Vendor
        if not db.query(Vendor).filter_by(project_id=project_id, id=payload.project_vendor_id).first():
            raise HTTPException(status_code=404, detail="Supplier not found in this event")
    task = Task(
        project_id=project_id,
        function_id=payload.function_id,
        project_vendor_id=payload.project_vendor_id,
        title=payload.title.strip(),
        description=clean_optional(payload.description),
        assigned_to=payload.assigned_to,
        created_by_user_id=created_by_user_id,
        status=payload.status,
        priority=payload.priority,
        category=payload.category,
        due_date=payload.due_date,
        meeting_id=payload.meeting_id,
        completed_at=now_utc() if payload.status == "DONE" else None,
    )
    db.add(task)
    db.flush()
    return task


def update_project_task(db: Session, task: Task, payload: TaskUpdate, membership: ProjectMember) -> Task:
    updates = payload.model_dump(exclude_unset=True)
    if not can_manage_tasks(membership):
        if not can_assignee_update_status(membership, task) or set(updates) - ASSIGNED_STATUS_ONLY_FIELDS:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient event permissions")
    if "assigned_to" in updates:
        validate_assignee(db, task.project_id, updates["assigned_to"])
    if "function_id" in updates:
        validate_function(db, task.project_id, updates["function_id"])
    if "meeting_id" in updates:
        validate_meeting(db, task.project_id, updates["meeting_id"])
    for field in {"title", "description"}:
        if field in updates:
            updates[field] = clean_optional(updates[field]) if field == "description" else str(updates[field]).strip()
    old_status = task.status
    for field, value in updates.items():
        setattr(task, field, value)
    if "status" in updates and updates["status"] != old_status:
        task.completed_at = now_utc() if updates["status"] == "DONE" else None
    task.updated_at = now_utc()
    db.flush()
    return task


def task_summary(db: Session, project_id: UUID, *, current_user_id: UUID, function_id: UUID | None = None) -> TaskSummary:
    query = db.query(Task).filter(Task.project_id == project_id)
    if function_id is not None:
        query = query.filter(Task.function_id == function_id)
    tasks = query.all()
    total = len(tasks)
    completed = sum(1 for task in tasks if task.status == "DONE")
    cancelled = sum(1 for task in tasks if task.status == "CANCELLED")
    in_progress = sum(1 for task in tasks if task.status == "IN_PROGRESS")
    todo = sum(1 for task in tasks if task.status == "TODO")
    overdue = sum(1 for task in tasks if is_overdue(task.due_date, task.status))
    due_today = sum(1 for task in tasks if is_due_today(task.due_date, task.status))
    due_soon = sum(1 for task in tasks if is_due_soon(task.due_date, task.status))
    high_priority_outstanding = sum(1 for task in tasks if task.priority in {"HIGH", "URGENT"} and not is_closed(task.status))
    my_tasks = sum(1 for task in tasks if task.assigned_to == current_user_id)
    actionable_total = total - cancelled
    completion_percentage = round((completed / actionable_total) * 100) if actionable_total else 0
    return TaskSummary(
        project_id=project_id,
        total=total,
        todo=todo,
        in_progress=in_progress,
        completed=completed,
        cancelled=cancelled,
        overdue=overdue,
        due_today=due_today,
        due_soon=due_soon,
        high_priority_outstanding=high_priority_outstanding,
        completion_percentage=completion_percentage,
        my_tasks=my_tasks,
    )


def set_task_status(db: Session, task: Task, membership: ProjectMember, next_status: str) -> Task:
    return update_project_task(db, task, TaskUpdate(status=next_status), membership)


def list_task_assignees(db: Session, project_id: UUID) -> list[TaskAssigneeRead]:
    rows = db.query(ProjectMember, User).join(User, User.id == ProjectMember.user_id).filter(ProjectMember.project_id == project_id).order_by(User.name.asc().nullslast(), User.email.asc().nullslast()).all()
    return [TaskAssigneeRead(user_id=member.user_id, name=user.name, email=user.email, role=member.role) for member, user in rows]
