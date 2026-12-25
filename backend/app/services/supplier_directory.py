from uuid import UUID

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.api.dependencies import trusted_backend_write
from app.models.customer_account import CustomerAccount, CustomerAccountMember
from app.models.project import Project
from app.models.vendor import SupplierIdentity
from app.services.supplier_matching import normalized_name


def is_account_member(db: Session, project: Project, user_id: UUID) -> bool:
    return db.query(CustomerAccountMember.id).filter_by(
        customer_account_id=project.customer_account_id, user_id=user_id, status="ACTIVE"
    ).first() is not None


def directory_entry(db: Session, project: Project, identity_id: UUID, user_id: UUID) -> SupplierIdentity:
    if not is_account_member(db, project, user_id):
        raise HTTPException(403, "The account supplier directory is not available to this member")
    identity = db.query(SupplierIdentity).filter_by(id=identity_id, customer_account_id=project.customer_account_id, merged_into_id=None).first()
    if not identity:
        raise HTTPException(404, "Supplier identity not found")
    return identity


def find_directory_matches(db: Session, project: Project, name: str) -> list[SupplierIdentity]:
    normalized = normalized_name(name)
    return [entry for entry in db.query(SupplierIdentity).filter_by(customer_account_id=project.customer_account_id, merged_into_id=None)
            if normalized and normalized in {normalized_name(value) for value in [entry.name, *(entry.aliases or [])]}]


def lock_directory(db: Session, project: Project) -> None:
    with trusted_backend_write(db):
        db.query(CustomerAccount.id).filter_by(id=project.customer_account_id).with_for_update().one()


def create_directory_entry(db: Session, project: Project, name: str, category: str, provider_id: UUID | None = None) -> SupplierIdentity:
    with trusted_backend_write(db):
        identity = SupplierIdentity(customer_account_id=project.customer_account_id, name=name, category=category,
                                    provider_user_id=provider_id, aliases=[])
        db.add(identity)
        db.flush()
    return identity
