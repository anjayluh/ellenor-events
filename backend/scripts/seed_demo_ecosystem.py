"""Seed a labelled, interconnected Ellenor Events demo ecosystem.

This script is intentionally opt-in. It refuses production, requires an
explicit confirmation value, and needs a local manifest mapping demo personas
to already-created authentication user IDs when remote Supabase Auth is used.
It never creates passwords, sends messages, or creates payment records.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from uuid import UUID, uuid5

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.core.config import settings
from app.db.session import SessionLocal
from app.models import (
    AccountEntitlement,
    CustomerAccount,
    CustomerAccountMember,
    Meeting,
    Notification,
    NotificationPreference,
    Project,
    ProjectBudgetCategory,
    ProjectBudgetItem,
    ProjectCommunication,
    ProjectCommunicationRecipient,
    ProjectCommunicationRead,
    ProjectGuest,
    ProjectGuestInvitation,
    ProjectMember,
    ProjectSettings,
    ProjectTimelineItem,
    Task,
    User,
    Vendor,
    VendorBooking,
    VendorPortfolioItem,
    VendorProfile,
)

DEMO_NAMESPACE = UUID("2fbc45dd-2d10-4ad9-9f17-3bbbe0b8ce93")
CONFIRMATION = "SEED_ISOLATED_DEMO_DATA"

PERSONAS = {
    "bride": ("Nabirye Achen", "EVENT_OWNER", "demo.bride@example.test", "+256 700 900 101"),
    "groom": ("Kato Mugisha", "EVENT_OWNER", "demo.groom@example.test", "+256 700 900 102"),
    "organiser": ("Doreen Namukasa", "EVENT_OWNER", "demo.organiser@example.test", "+256 700 900 103"),
    "introduction_host": ("Moses Ssemanda", "EVENT_OWNER", "demo.introduction@example.test", "+256 700 900 104"),
    "birthday_host": ("Aisha Nakitende", "EVENT_OWNER", "demo.birthday@example.test", "+256 700 900 105"),
    "chair": ("Grace Atim", "EVENT_OWNER", "demo.chair@example.test", "+256 700 900 106"),
    "committee_one": ("Brian Okello", "EVENT_OWNER", "demo.committee.one@example.test", "+256 700 900 107"),
    "committee_two": ("Sarah Nakato", "EVENT_OWNER", "demo.committee.two@example.test", "+256 700 900 108"),
    "family_viewer": ("Auntie Prossy Nambasa", "EVENT_OWNER", "demo.family@example.test", "+256 700 900 109"),
    "guest_viewer": ("Peter Wekesa", "EVENT_OWNER", "demo.guest@example.test", "+256 700 900 110"),
    "makeup": ("Mirembe Bridal Studio", "SERVICE_PROVIDER", "demo.makeup@example.test", "+256 700 900 201"),
    "hair": ("Najjemba Hair Atelier", "SERVICE_PROVIDER", "demo.hair@example.test", "+256 700 900 202"),
    "decor": ("Kampala Garden Events", "SERVICE_PROVIDER", "demo.decor@example.test", "+256 700 900 203"),
    "hire": ("Nile Tent and Chair Hire", "SERVICE_PROVIDER", "demo.hire@example.test", "+256 700 900 204"),
    "venue": ("The Olive Garden, Najjera", "SERVICE_PROVIDER", "demo.venue@example.test", "+256 700 900 205"),
    "catering": ("Luwero Table Catering", "SERVICE_PROVIDER", "demo.catering@example.test", "+256 700 900 206"),
    "photo": ("Lake Victoria Stories", "SERVICE_PROVIDER", "demo.photo@example.test", "+256 700 900 207"),
    "cake": ("Kira Cake House", "SERVICE_PROVIDER", "demo.cake@example.test", "+256 700 900 208"),
    "sound": ("Pearl Sound and Lights", "SERVICE_PROVIDER", "demo.sound@example.test", "+256 700 900 209"),
    "florist": ("Nakasero Blooms", "SERVICE_PROVIDER", "demo.florist@example.test", "+256 700 900 210"),
}

PROJECTS = {
    "wedding": ("wedding", "Nabirye & Kato — Garden Wedding", "bride", "groom", date(2027, 5, 22), "Kampala"),
    "introduction": ("introduction", "Achen Family Introduction Ceremony", "introduction_host", None, date(2027, 3, 13), "Mukono"),
    "birthday": ("linked", "Aisha’s 40th Birthday Celebration", "birthday_host", None, date(2027, 2, 6), "Entebbe"),
    "organiser_wedding": ("wedding", "Nansubuga & Ssebuuma — Family Wedding", "organiser", None, date(2027, 8, 14), "Wakiso"),
}


def stable_id(key: str) -> UUID:
    return uuid5(DEMO_NAMESPACE, key)


def upsert(db, model, identity: UUID, identity_field: str = "id", **values):
    row = db.get(model, identity) if identity_field == "id" else db.query(model).filter(getattr(model, identity_field) == identity).one_or_none()
    if row is None:
        row = model(**{identity_field: identity}, **values)
        db.add(row)
    else:
        for key, value in values.items():
            setattr(row, key, value)
    return row


def load_manifest(path: str | None) -> dict[str, str]:
    if not path:
        return {}
    payload = json.loads(Path(path).read_text())
    return {str(key): str(value["id"] if isinstance(value, dict) else value) for key, value in payload.items()}


def user_id_for(persona: str, manifest: dict[str, str], allow_unlinked_personas: bool = False) -> UUID:
    if persona in manifest:
        return UUID(manifest[persona])
    if settings.uses_remote_supabase_auth and not allow_unlinked_personas:
        raise RuntimeError(f"Remote Supabase Auth requires an existing auth user ID for demo persona: {persona}")
    return stable_id(f"user:{persona}")


def seed_user(db, persona: str, manifest: dict[str, str], allow_unlinked_personas: bool = False) -> UUID:
    name, account_type, email, phone = PERSONAS[persona]
    identity = user_id_for(persona, manifest, allow_unlinked_personas)
    user = db.get(User, identity)
    if user is None:
        user = User(id=identity)
        db.add(user)
    user.name = name
    user.email = email
    user.phone = phone
    user.account_type = account_type
    user.status = "ACTIVE"
    return identity


def add_member(db, project_id: UUID, user_id: UUID, role: str, permissions: str, budget_visibility: str = "NO_ACCESS") -> None:
    row = db.query(ProjectMember).filter_by(project_id=project_id, user_id=user_id).one_or_none()
    if row is None:
        row = ProjectMember(project_id=project_id, user_id=user_id)
        db.add(row)
    row.role = role
    row.permissions_level = permissions
    row.permissions_json = {"demo": True}
    row.budget_visibility_mode = budget_visibility


def add_account(db, owner_id: UUID, account_id: UUID, name: str) -> None:
    account = upsert(db, CustomerAccount, account_id, name=name, status="ACTIVE")
    member = db.query(CustomerAccountMember).filter_by(customer_account_id=account.id, user_id=owner_id).one_or_none()
    if member is None:
        db.add(CustomerAccountMember(customer_account_id=account.id, user_id=owner_id, role="OWNER", status="ACTIVE"))
    entitlement = db.query(AccountEntitlement).filter_by(customer_account_id=account.id, key="early_access").one_or_none()
    if entitlement is None:
        db.add(AccountEntitlement(customer_account_id=account.id, key="early_access", quantity=None, used_quantity=0, status="ACTIVE", metadata_json={"source": "DEMO_EARLY_ACCESS", "demo": True, "access_mode": "disabled"}))


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed isolated Ellenor Events demo data")
    parser.add_argument("--manifest", help="JSON map of persona names to existing Supabase Auth user IDs")
    parser.add_argument("--owner-user-id", help="Existing Ellenor Events owner ID for a narrowly scoped account seed")
    parser.add_argument("--account-id", help="Existing customer account ID for a narrowly scoped account seed")
    parser.add_argument("--allow-unlinked-personas", action="store_true", help="Create clearly labelled local demo profile rows for personas without Auth accounts")
    parser.add_argument("--confirm", required=True, help="Must equal SEED_ISOLATED_DEMO_DATA")
    args = parser.parse_args()
    if args.confirm != CONFIRMATION:
        raise SystemExit("Refusing to seed: pass --confirm SEED_ISOLATED_DEMO_DATA")
    if settings.environment.lower() == "production" or os.getenv("DEMO_SEED_ALLOW_PRODUCTION") != "true":
        raise SystemExit("Refusing to seed production. Use an isolated development or preview database.")

    manifest = load_manifest(args.manifest)
    if bool(args.owner_user_id) != bool(args.account_id):
        raise SystemExit("Pass both --owner-user-id and --account-id together")
    existing_account_id = UUID(args.account_id) if args.account_id else None
    if args.owner_user_id:
        manifest["bride"] = args.owner_user_id
    now = datetime.now(timezone.utc)
    with SessionLocal() as db:
        if existing_account_id:
            owner_id = UUID(args.owner_user_id)
            if db.get(User, owner_id) is None:
                raise SystemExit(f"Owner user not found: {owner_id}")
            users = {"bride": owner_id}
            users.update({key: seed_user(db, key, manifest, args.allow_unlinked_personas) for key in PERSONAS if key != "bride"})
        else:
            users = {key: seed_user(db, key, manifest, args.allow_unlinked_personas) for key in PERSONAS}
        db.flush()
        accounts = {}
        if existing_account_id:
            if db.get(CustomerAccount, existing_account_id) is None:
                raise SystemExit(f"Customer account not found: {existing_account_id}")
            accounts = {owner_key: existing_account_id for owner_key in ("bride", "introduction_host", "birthday_host", "organiser")}
            member = db.query(CustomerAccountMember).filter_by(customer_account_id=existing_account_id, user_id=users["bride"]).one_or_none()
            if member is None:
                db.add(CustomerAccountMember(customer_account_id=existing_account_id, user_id=users["bride"], role="OWNER", status="ACTIVE"))
            entitlement = db.query(AccountEntitlement).filter_by(customer_account_id=existing_account_id, key="early_access").one_or_none()
            if entitlement is None:
                db.add(AccountEntitlement(customer_account_id=existing_account_id, key="early_access", quantity=None, used_quantity=0, status="ACTIVE", metadata_json={"source": "DEMO_EARLY_ACCESS", "demo": True, "access_mode": "disabled"}))
        else:
            for owner_key, account_name in (("bride", "Nabirye & Kato Demo Account"), ("introduction_host", "Achen Family Demo Account"), ("birthday_host", "Aisha Celebration Demo Account"), ("organiser", "Doreen Events Demo Account")):
                account_id = stable_id(f"account:{owner_key}")
                accounts[owner_key] = account_id
                add_account(db, users[owner_key], account_id, account_name)

        projects = {}
        for key, (event_type, title, owner_key, partner_key, event_date, location) in PROJECTS.items():
            project_id = stable_id(f"project:{key}")
            projects[key] = project_id
            effective_owner_key = "bride" if existing_account_id else owner_key
            upsert(db, Project, project_id, type=event_type, title=f"[DEMO] {title}", customer_account_id=accounts["bride" if key == "wedding" else owner_key], owner_user_id=users[effective_owner_key], partner_user_id=users[partner_key] if partner_key else None, event_date=event_date, status="active")
            db.flush()
            add_member(db, project_id, users[effective_owner_key], "OWNER", "admin", "FULL_ACCESS")
            if existing_account_id and owner_key != effective_owner_key:
                add_member(db, project_id, users[owner_key], "COMMITTEE_CHAIR", "committee_admin", "SUMMARY_ACCESS")
            if partner_key:
                add_member(db, project_id, users[partner_key], "PARTNER", "admin", "FULL_ACCESS")
            if key == "wedding":
                add_member(db, project_id, users["chair"], "COMMITTEE_CHAIR", "committee_admin", "SUMMARY_ACCESS")
                add_member(db, project_id, users["committee_one"], "COMMITTEE_MEMBER", "planner", "NO_ACCESS")
                add_member(db, project_id, users["committee_two"], "COMMITTEE_MEMBER", "planner", "NO_ACCESS")
                add_member(db, project_id, users["family_viewer"], "FAMILY_VIEWER", "viewer", "CONTRIBUTION_ONLY")
                add_member(db, project_id, users["guest_viewer"], "GUEST_VIEWER", "viewer", "NO_ACCESS")
            upsert(db, ProjectSettings, project_id, identity_field="project_id", whatsapp_first=False, email_fallback=True, rsvp_required=True, budget_editing_mode="owners_only", vendor_mode="directory")
            upsert(db, NotificationPreference, project_id, identity_field="project_id", whatsapp_enabled=False, email_fallback_enabled=True, meeting_updates=True, invite_updates=True, budget_updates=True)
        db.flush()

        wedding = projects["wedding"]
        vendors = [
            ("Mirembe Bridal Studio", "MAKEUP", "Mirembe Bridal Studio", "Ntinda", "Trial and wedding-day makeup for the bride and bridal party.", "BOOKED", 850000),
            ("Najjemba Hair Atelier", "HAIR", "Najjemba Hair Atelier", "Kira", "Bridal hair preparation with a consultation and veil styling.", "CONFIRMED", 650000),
            ("Kampala Garden Events", "DECOR", "Kampala Garden Events", "Najjera", "Stage styling, centrepieces, florals and reception setup.", "QUOTED", 4200000),
            ("Nile Tent and Chair Hire", "HIRE", "Nile Tent and Chair Hire", "Bweyogerere", "Tent, chairs, tables and delivery for the introduction and wedding.", "CONTACTED", 2800000),
            ("The Olive Garden", "VENUE", "The Olive Garden, Najjera", "Najjera", "Garden venue with parking, washrooms and a covered reception option.", "SHORTLISTED", 6500000),
            ("Luwero Table Catering", "CATERING", "Luwero Table Catering", "Kampala", "Buffet service with traditional and contemporary menu options.", "BOOKED", 9800000),
            ("Lake Victoria Stories", "PHOTOGRAPHY", "Lake Victoria Stories", "Entebbe", "Photography and highlight film with a full-day wedding team.", "CONFIRMED", 3800000),
            ("Kira Cake House", "CAKE", "Kira Cake House", "Kira", "Three-tier celebration cake with tasting and delivery.", "SHORTLISTED", 900000),
            ("Pearl Sound and Lights", "ENTERTAINMENT", "Pearl Sound and Lights", "Kampala", "PA, lighting and DJ support for the reception programme.", "CONTACTED", 3200000),
            ("Nakasero Blooms", "FLORIST", "Nakasero Blooms", "Nakasero", "Personal flowers, buttonholes and reception arrangements.", "BOOKED", 1800000),
        ]
        vendor_rows = []
        for index, (name, category, contact, address, description, status, amount) in enumerate(vendors):
            vendor_id = stable_id(f"vendor:wedding:{index}")
            vendor_rows.append((vendor_id, amount))
            upsert(db, Vendor, vendor_id, project_id=wedding, name=name, category=category, contact_person=contact, phone=f"+256 700 910 {index + 1:03d}", email=f"demo.vendor.{index + 1}@example.test", address=address, website=None, service_description=description, status=status, notes="Demo provider — sample planning record.", event_day_contact=f"+256 700 920 {index + 1:03d}")
        db.flush()
        for index, provider_key in enumerate(("makeup", "hair", "decor", "hire", "venue", "catering", "photo", "cake", "sound", "florist")):
            name, _, email, phone = PERSONAS[provider_key]
            upsert(db, VendorProfile, users[provider_key], identity_field="user_id", business_name=name, category=vendors[index][1], contact_email=email, contact_phone=phone, location=vendors[index][3], bio=vendors[index][4], status="active")
        db.flush()
        for provider_key in ("makeup", "hair", "decor", "hire", "venue", "catering", "photo", "cake", "sound", "florist"):
            name, _, _, _ = PERSONAS[provider_key]
            upsert(db, VendorPortfolioItem, stable_id(f"portfolio:{provider_key}"), vendor_user_id=users[provider_key], title=f"{name} sample work", image_url="https://images.unsplash.com/photo-1519741497674-611481863552", caption="Demo portfolio item — sample provider record.")
            upsert(db, VendorBooking, stable_id(f"booking:wedding:{provider_key}"), project_id=wedding, vendor_user_id=users[provider_key], requested_by=users["bride"], status="booked" if provider_key in {"makeup", "hair", "catering", "photo", "florist"} else "requested", meeting_requested_at=now - timedelta(days=8), meeting_notes="Demo booking for product walkthrough.")

        category_ids = {}
        for category_name in ("Venue", "Catering", "Decor", "Photography", "Beauty", "Entertainment"):
            category_id = stable_id(f"budget-category:wedding:{category_name.lower()}")
            category_ids[category_name] = category_id
            upsert(db, ProjectBudgetCategory, category_id, project_id=wedding, name=category_name, description=f"{category_name} planning costs", sort_order=len(category_ids))
        db.flush()
        budget_items = [("Garden venue booking", "Venue", 6500000, 6500000, 0, 0), ("Reception catering", "Catering", 9800000, 9800000, 4900000, 4900000), ("Reception decor", "Decor", 4200000, 4200000, 2100000, 2100000), ("Photography and film", "Photography", 3800000, 3800000, 3800000, 0), ("Bridal beauty", "Beauty", 1500000, 1500000, 750000, 750000)]
        for index, (name, category, planned, committed, actual, paid) in enumerate(budget_items):
            vendor_id = vendor_rows[index][0] if index < len(vendor_rows) else None
            upsert(db, ProjectBudgetItem, stable_id(f"budget-item:wedding:{index}"), project_id=wedding, name=name, category_id=category_ids[category], category=category.upper(), description="Demo budget record for the customer dashboard.", vendor_id=vendor_id, planned_amount=planned, committed_amount=committed, actual_amount=actual, paid_amount=paid, currency="UGX", due_date=date(2027, 4, 1), status="PAID" if paid == actual and actual else "PARTIALLY_PAID" if paid > 0 else "COMMITTED", notes="Sample Ugandan planning figures.", created_by_user_id=users["bride"])

        schedule = [("Confirm garden venue", "VENDORS", 1, 18, "The Olive Garden, Najjera", "COMPLETED"), ("Committee menu tasting", "CATERING", 2, 12, "Luwero Table Catering, Kampala", "COMPLETED"), ("Send wedding invitations", "GUESTS", 4, 9, "Nabirye family home", "IN_PROGRESS"), ("Final decoration briefing", "DECOR", 15, 10, "Kampala Garden Events", "UPCOMING")]
        for index, (title, category, days_from_now, hour, location, status) in enumerate(schedule):
            start = now + timedelta(days=days_from_now, hours=hour - now.hour)
            upsert(db, ProjectTimelineItem, stable_id(f"timeline:wedding:{index}"), project_id=wedding, title=title, description="Demo schedule item for the wedding planning walkthrough.", category=category, start_at=start, end_at=start + timedelta(hours=1, minutes=30), location=location, assignee_user_id=users["chair"] if index % 2 else users["bride"], created_by_user_id=users["bride"], status=status, notes="Sample schedule record.", sort_order=index)
        tasks = [("Confirm final guest list", "committee_one", "DONE", 3), ("Review catering menu", "chair", "IN_PROGRESS", 8), ("Collect family speeches", "committee_two", "TODO", 12), ("Confirm transport plan", "groom", "TODO", 20)]
        for index, (title, assignee, status, due_days) in enumerate(tasks):
            task_categories = ("GUESTS", "VENDORS", "FAMILY", "LOGISTICS")
            upsert(db, Task, stable_id(f"task:wedding:{index}"), project_id=wedding, title=title, description="Demo task for the planning walkthrough.", assigned_to=users[assignee], created_by_user_id=users["bride"], status=status, priority="HIGH" if index == 1 else "MEDIUM", category=task_categories[index], due_date=date.today() + timedelta(days=due_days))

        guest_specs = [("Joan", "Auma", "Bride family", "attending"), ("Isaac", "Ssenyonga", "Friends", "pending"), ("Martha", "Nabirye", "Groom family", "not_attending"), ("Daniel", "Ochieng", "Church", "attending")]
        for index, (first, last, group, rsvp) in enumerate(guest_specs):
            guest_id = stable_id(f"guest:wedding:{index}")
            upsert(db, ProjectGuest, guest_id, project_id=wedding, first_name=first, last_name=last, display_name=f"{first} {last}", email=f"demo.guest.{index + 1}@example.test", phone=f"+256 700 930 {index + 1:03d}", category="Wedding guest", group_name=group, notes="Demo guest — no real invitation is sent.", invitation_status="SENT", rsvp_status=rsvp.upper(), rsvp_responded_at=now - timedelta(days=index + 1) if rsvp != "pending" else None, rsvp_attendee_count=1, rsvp_note="Looking forward to the celebration." if rsvp == "attending" else None)
            db.flush()
            upsert(db, ProjectGuestInvitation, stable_id(f"guest-invitation:wedding:{index}"), project_guest_id=guest_id, project_id=wedding, recipient_email=f"demo.guest.{index + 1}@example.test", recipient_name=f"{first} {last}", token=f"demo-wedding-{index + 1}", status="RESPONDED" if rsvp != "pending" else "SENT", sent_at=now - timedelta(days=10), opened_at=now - timedelta(days=8) if rsvp != "pending" else None, responded_at=now - timedelta(days=index + 1) if rsvp != "pending" else None, provider_reference="demo-no-delivery")

        communication_id = stable_id("communication:wedding:welcome")
        upsert(db, ProjectCommunication, communication_id, project_id=wedding, author_user_id=users["bride"], title="Welcome to the wedding planning space", body="We are using this space to keep the committee, family and suppliers aligned as the day comes together.", communication_type="ANNOUNCEMENT", priority="IMPORTANT", audience_mode="ALL_MEMBERS", is_pinned=True, is_archived=False)
        db.flush()
        for recipient in ("groom", "chair", "committee_one", "committee_two", "family_viewer", "guest_viewer"):
            recipient_row = db.query(ProjectCommunicationRecipient).filter_by(communication_id=communication_id, recipient_user_id=users[recipient]).one_or_none()
            if recipient_row is None:
                db.add(ProjectCommunicationRecipient(communication_id=communication_id, project_id=wedding, recipient_user_id=users[recipient]))
        meeting_id = stable_id("meeting:wedding:committee")
        upsert(db, Meeting, meeting_id, project_id=wedding, type="PLANNING", title="Committee planning evening", agenda="Guest list, catering menu and transport", notes="Demo meeting record.", decisions_log="Keep the family seating list together.", status="scheduled", scheduled_time=now + timedelta(days=5), created_by=users["bride"], category="COMMITTEE", description="A short planning check-in.", location="Nabirye family home", start_at=now + timedelta(days=5), end_at=now + timedelta(days=5, hours=2), timezone="Africa/Kampala")
        upsert(db, Notification, stable_id("notification:wedding:chair"), project_id=wedding, recipient_user_id=users["chair"], recipient_contact=PERSONAS["chair"][2], channel="email", provider="mock", subject="A new planning update", body="The wedding committee has a new update to review.", status="prepared", provider_payload={"demo": True})

        additional_demo_data = {
            "introduction": ("Kampala Garden Events", "DECOR", 2800000, "Confirm family seating and introduction decor", "Achen family home, Mukono", "Auntie Rose"),
            "birthday": ("Luwero Table Catering", "CATERING", 3600000, "Confirm birthday menu and cake timing", "Entebbe Botanical Gardens", "Sarah Nakato"),
            "organiser_wedding": ("Lake Victoria Stories", "PHOTOGRAPHY", 5200000, "Shortlist photography and videography teams", "Wakiso wedding venue", "Doreen Namukasa"),
        }
        for project_key, (vendor_name, category, amount, task_title, location, guest_name) in additional_demo_data.items():
            project_id = projects[project_key]
            owner_key = PROJECTS[project_key][2]
            vendor_id = stable_id(f"vendor:{project_key}:primary")
            upsert(db, Vendor, vendor_id, project_id=project_id, name=vendor_name, category=category, contact_person=vendor_name, phone=f"+256 700 940 {list(additional_demo_data).index(project_key) + 1:03d}", email=f"demo.{project_key}.vendor@example.test", address=location, service_description=f"Demo {category.lower()} provider for a Ugandan {PROJECTS[project_key][0]}.", status="SHORTLISTED", notes="Demo provider — sample planning record.", event_day_contact=None)
            db.flush()
            category_id = stable_id(f"budget-category:{project_key}:planning")
            upsert(db, ProjectBudgetCategory, category_id, project_id=project_id, name="Planning", description="Sample planning costs", sort_order=1)
            db.flush()
            upsert(db, ProjectBudgetItem, stable_id(f"budget-item:{project_key}:primary"), project_id=project_id, name=f"{vendor_name} booking", category_id=category_id, category=category, description="Demo financial planning record.", vendor_id=vendor_id, planned_amount=amount, committed_amount=amount, actual_amount=amount * 0.25, paid_amount=amount * 0.1, currency="UGX", due_date=PROJECTS[project_key][4] - timedelta(days=30), status="PARTIALLY_PAID", notes="Sample Ugandan planning figures.", created_by_user_id=users[owner_key])
            start = now + timedelta(days=7 + list(additional_demo_data).index(project_key), hours=2)
            upsert(db, ProjectTimelineItem, stable_id(f"timeline:{project_key}:primary"), project_id=project_id, title=task_title, description="Demo timeline item for the event walkthrough.", category=category, start_at=start, end_at=start + timedelta(hours=1), location=location, assignee_user_id=users[owner_key], created_by_user_id=users[owner_key], status="UPCOMING", notes="Sample schedule record.", sort_order=1)
            task_category = category if category in {"DECOR", "VENDORS"} else "VENDORS"
            upsert(db, Task, stable_id(f"task:{project_key}:primary"), project_id=project_id, title=task_title, description="Demo task for the event walkthrough.", assigned_to=users[owner_key], created_by_user_id=users[owner_key], status="IN_PROGRESS", priority="MEDIUM", category=task_category, due_date=PROJECTS[project_key][4] - timedelta(days=45))
            guest_id = stable_id(f"guest:{project_key}:primary")
            upsert(db, ProjectGuest, guest_id, project_id=project_id, first_name=guest_name.split()[0], last_name="Demo", display_name=guest_name, email=f"demo.{project_key}.guest@example.test", phone=f"+256 700 950 {list(additional_demo_data).index(project_key) + 1:03d}", category="Family", group_name="Demo guests", notes="Demo guest — no real invitation is sent.", invitation_status="NOT_SENT", rsvp_status="PENDING", rsvp_attendee_count=1)
            db.flush()
            upsert(db, ProjectCommunication, stable_id(f"communication:{project_key}:welcome"), project_id=project_id, author_user_id=users[owner_key], title="Planning notes for the team", body="This sample event is ready for a focused planning walkthrough.", communication_type="UPDATE", priority="NORMAL", audience_mode="ALL_MEMBERS", is_pinned=False, is_archived=False)
        db.commit()
        print(f"Seeded isolated demo ecosystem: {len(users)} personas, {len(projects)} projects, {len(vendors)} wedding vendors.")


if __name__ == "__main__":
    main()
