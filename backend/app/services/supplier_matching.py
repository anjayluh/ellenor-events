from difflib import SequenceMatcher
import unicodedata
from urllib.parse import urlsplit
from uuid import UUID

from sqlalchemy.orm import Session

from app.models.vendor import Vendor
from app.schemas.vendor import SupplierMatch, VendorCreate


def normalized_name(value: str | None) -> str:
    cleaned = unicodedata.normalize("NFKD", (value or "").casefold())
    return " ".join("".join(character if character.isalnum() else " " for character in cleaned if not unicodedata.combining(character)).split())


def normalized_phone(value: str | None) -> str:
    digits = "".join(character for character in value or "" if character.isascii() and character.isdigit())
    if digits.startswith("00256"):
        digits = digits[2:]
    if len(digits) == 10 and digits.startswith("0"):
        digits = "256" + digits[1:]
    if len(digits) == 9 and digits.startswith(("7", "3", "4", "2")):
        digits = "256" + digits
    return digits if len(digits) >= 9 else ""


def normalized_website(value: str | None) -> str:
    if not value:
        return ""
    try:
        host = urlsplit(value if "://" in value else "//" + value).hostname
    except ValueError:
        return ""
    return (host or "").casefold().removeprefix("www.").rstrip(".")


def supplier_matches(db: Session, project_id: UUID, candidate: VendorCreate) -> list[SupplierMatch]:
    name = normalized_name(candidate.name)
    if not name:
        return []
    signals = (
        ("Same phone", normalized_phone, "phone"),
        ("Same email", lambda value: str(value or "").strip().casefold(), "email"),
        ("Same website", normalized_website, "website"),
        ("Same location", normalized_name, "address"),
    )
    candidate_signals = [(label, normalize, field, normalize(getattr(candidate, field))) for label, normalize, field in signals]
    matches: list[SupplierMatch] = []
    for supplier in db.query(Vendor).filter_by(project_id=project_id).order_by(Vendor.id):
        supplier_name = normalized_name(supplier.name)
        if not supplier_name:
            continue
        exact = name == supplier_name
        similar = min(len(name), len(supplier_name)) >= 5 and SequenceMatcher(None, name, supplier_name, autojunk=False).ratio() >= 0.83
        reasons = [label for label, normalize, field, value in candidate_signals if value and value == normalize(getattr(supplier, field))]
        if not exact and not similar and not any(reason != "Same location" for reason in reasons):
            continue
        if exact or similar:
            reasons.insert(0, "Same normalized name" if exact else "Similar name")
        matches.append(SupplierMatch(
            id=supplier.id, name=supplier.name, category=supplier.category, address=supplier.address,
            outcome="EXACT" if exact else "POSSIBLE", signals=reasons,
        ))
    return sorted(matches, key=lambda item: (item.outcome != "EXACT", -len(item.signals), item.name.casefold()))
