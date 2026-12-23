from uuid import UUID

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.project_function import ProjectFunction


def find_function(db: Session, project_id: UUID, function_id: UUID) -> ProjectFunction:
    item = db.query(ProjectFunction).filter_by(project_id=project_id, id=function_id).first()
    if item is None:
        raise HTTPException(404, "Function not found in this event.")
    return item


def validate_function(db: Session, project_id: UUID, function_id: UUID | None) -> None:
    if function_id is not None:
        find_function(db, project_id, function_id)
