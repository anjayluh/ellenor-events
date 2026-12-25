from uuid import UUID

from sqlalchemy.orm import Session

from app.models.project_guest import ProjectGuest
from app.schemas.project_guest import GuestMatch, ProjectGuestCreate
from app.services.supplier_matching import normalized_name, normalized_phone


def guest_matches(db: Session, project_id: UUID, candidate: ProjectGuestCreate) -> list[GuestMatch]:
    name = normalized_name(f"{candidate.first_name} {candidate.last_name or ''}")
    email = (str(candidate.email) if candidate.email else "").strip().casefold()
    phone = normalized_phone(candidate.phone)
    matches = []
    for guest in db.query(ProjectGuest).filter_by(project_id=project_id).order_by(ProjectGuest.id):
        signals = []
        if name and name == normalized_name(guest.display_name):
            signals.append("Same name")
        if email and email == (guest.email or "").strip().casefold():
            signals.append("Same email")
        if phone and phone == normalized_phone(guest.phone):
            signals.append("Same phone")
        if signals:
            matches.append(GuestMatch(id=guest.id, display_name=guest.display_name, signals=signals))
    return matches[:20]
