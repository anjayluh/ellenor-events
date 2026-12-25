from uuid import UUID

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.api.dependencies import trusted_backend_write
from app.models.customer_account import CustomerAccount
from app.models.vendor import SupplierClaimInvite, SupplierIdentity, Vendor
from app.services.audit_service import write_audit_log
from app.services.supplier_matching import normalized_name


def merge_supplier_identities(db: Session, source_id: UUID, target_id: UUID, actor_id: UUID) -> None:
    if source_id == target_id:
        raise HTTPException(422, "Choose two different businesses.")
    with trusted_backend_write(db):
        source = db.query(SupplierIdentity).filter_by(id=source_id, merged_into_id=None).first()
        target = db.query(SupplierIdentity).filter_by(id=target_id, merged_into_id=None).first()
        if not source or not target or source.customer_account_id != target.customer_account_id:
            raise HTTPException(404, "Businesses must belong to the same account.")
        db.query(CustomerAccount.id).filter_by(id=source.customer_account_id).with_for_update().one()
        db.refresh(source, with_for_update=True)
        db.refresh(target, with_for_update=True)
        if source.merged_into_id or target.merged_into_id or source.provider_user_id or target.provider_user_id:
            raise HTTPException(409, "Linked or previously merged businesses require manual review.")
        if db.query(SupplierClaimInvite).filter(SupplierClaimInvite.supplier_identity_id.in_([source_id, target_id])).first():
            raise HTTPException(409, "Businesses with invitation history require manual review.")
        vendors = db.query(Vendor).filter(Vendor.supplier_identity_id.in_([source_id, target_id])).all()
        if any(vendor.provider_user_id for vendor in vendors) or len({vendor.project_id for vendor in vendors}) != len(vendors):
            raise HTTPException(409, "The businesses share an event or provider link. Resolve that conflict first.")
        aliases = []
        seen = {normalized_name(target.name)}
        for alias in [*(target.aliases or []), source.name, *(source.aliases or [])]:
            key = normalized_name(alias)
            if key and key not in seen:
                aliases.append(alias)
                seen.add(key)
        if len(aliases) > 20:
            raise HTTPException(409, "The combined trading names exceed the supported limit.")
        target.aliases = aliases
        for vendor in vendors:
            if vendor.supplier_identity_id == source_id:
                vendor.supplier_identity_id = target_id
        source.merged_into_id = target_id
        write_audit_log(db, "supplier.identity_merged", actor_user_id=actor_id,
                        metadata={"source_id": str(source_id), "target_id": str(target_id)})
        db.flush()
    db.commit()
