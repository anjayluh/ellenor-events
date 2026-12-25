from decimal import Decimal

from app.models.project_member import ProjectMember
from app.models.vendor_portal import VendorProfile

from conftest import auth_headers, create_project_with_member, create_user
from test_project_vendors import add_vendor_entitlement


def test_supplier_tasks_and_documents_respect_event_scope(client, db_session, monkeypatch):
    from app.api import documents
    from test_project_documents import FakeDocumentStorage

    monkeypatch.setattr(documents, "storage_client", FakeDocumentStorage())
    owner = create_user(db_session)
    event = create_project_with_member(db_session, owner)
    other = create_project_with_member(db_session, owner)
    add_vendor_entitlement(db_session, event)
    db_session.commit()
    headers = auth_headers(owner)
    vendor = client.post(f"/projects/{event.id}/vendors", headers=headers, json={"name": "Pearl Caterers", "category": "CATERING"})
    assert vendor.status_code == 200
    vendor_id = vendor.json()["id"]
    task = client.post(f"/projects/{event.id}/tasks", headers=headers, json={"title": "Confirm menu", "category": "VENDORS", "project_vendor_id": vendor_id})
    assert task.status_code == 200, task.text
    assert client.post(f"/projects/{other.id}/tasks", headers=headers, json={"title": "Wrong event", "project_vendor_id": vendor_id}).status_code == 404
    upload = client.post(f"/projects/{event.id}/documents", headers=headers, data={"category": "QUOTATION", "project_vendor_id": vendor_id}, files={"file": ("quote.pdf", b"quote", "application/pdf")})
    assert upload.status_code == 201, upload.text
    assert client.post(f"/projects/{other.id}/documents", headers=headers, data={"project_vendor_id": vendor_id}, files={"file": ("quote.pdf", b"quote", "application/pdf")}).status_code == 404
    assert len(client.get(f"/projects/{event.id}/tasks?project_vendor_id={vendor_id}", headers=headers).json()) == 1
    assert len(client.get(f"/projects/{event.id}/documents?project_vendor_id={vendor_id}", headers=headers).json()) == 1
    assert client.delete(f"/projects/{event.id}/vendors/{vendor_id}", headers=headers).status_code == 409


def test_manual_supplier_quote_and_venue_spaces_are_scoped(client, db_session):
    owner = create_user(db_session)
    outsider = create_user(db_session)
    event = create_project_with_member(db_session, owner)
    other = create_project_with_member(db_session, outsider)
    add_vendor_entitlement(db_session, event)
    db_session.commit()
    headers = auth_headers(owner)
    vendors = f"/projects/{event.id}/vendors"
    venue = client.post(vendors, headers=headers, json={"name": "Pearl Gardens", "category": "VENUE"})
    assert venue.status_code == 200, venue.text
    vendor_id = venue.json()["id"]
    spaces = f"{vendors}/{vendor_id}/spaces"
    space = client.post(spaces, headers=headers, json={"name": "Lake Hall", "capacity": 200})
    assert space.status_code == 200, space.text
    assert client.post(spaces, headers=headers, json={"name": "LAKE HALL"}).status_code == 409
    assert client.post(spaces, headers=auth_headers(outsider), json={"name": "Private"}).status_code == 403
    assert client.get(spaces, headers=headers).json()[0]["capacity"] == 200
    quote_root = f"/vendors/projects/{event.id}"
    payload = {"project_vendor_id": vendor_id, "subject": "Hall hire", "quote_amount": "450000", "quote_notes": "Day hire"}
    assert client.post(f"/vendors/projects/{other.id}/manual-quotes", headers=headers, json=payload).status_code == 403
    quote = client.post(f"{quote_root}/manual-quotes", headers=headers, json=payload)
    assert quote.status_code == 200, quote.text
    assert client.delete(f"{vendors}/{vendor_id}", headers=headers).status_code == 409
    quote_path = f"{quote_root}/enquiries/{quote.json()['id']}"
    assert client.post(f"{quote_path}/confirm", headers=headers).status_code == 409
    approved = client.post(f"{quote_path}/approve", headers=headers, json={"quote_amount": "450000", "quote_currency": "UGX", "quote_notes": "Day hire"})
    assert approved.status_code == 200, approved.text
    confirmed = client.post(f"{quote_path}/confirm", headers=headers)
    assert confirmed.status_code == 200, confirmed.text
    assert client.post(f"{quote_path}/confirm", headers=headers).json() == confirmed.json()
    item = client.get(f"/projects/{event.id}/budget/{confirmed.json()['budget_item_id']}", headers=headers).json()
    assert item["vendor_id"] == vendor_id
    assert Decimal(item["committed_amount"]) == Decimal("450000")
    assert Decimal(item["paid_amount"]) == 0


def test_approved_quote_books_once_and_creates_only_an_event_budget_commitment(client, db_session):
    owner = create_user(db_session)
    outsider = create_user(db_session)
    chair = create_user(db_session)
    provider = create_user(db_session)
    provider.account_type = "SERVICE_PROVIDER"
    event = create_project_with_member(db_session, owner)
    other_event = create_project_with_member(db_session, owner)
    add_vendor_entitlement(db_session, event)
    db_session.add(ProjectMember(project_id=event.id, user_id=chair.id, role="COMMITTEE_CHAIR", budget_visibility_mode="SUMMARY_ACCESS"))
    db_session.add(VendorProfile(user_id=provider.id, business_name="Pearl Studio", category="Photography", status="active"))
    db_session.commit()
    owner_headers, provider_headers = auth_headers(owner), auth_headers(provider)
    root = f"/vendors/projects/{event.id}"
    enquiry = client.post(f"{root}/enquiries", headers=owner_headers, json={
        "vendor_user_id": str(provider.id), "subject": "Ceremony photos", "message": "Quote for the ceremony.",
    })
    assert enquiry.status_code == 200, enquiry.text
    quote_id = enquiry.json()["id"]
    provider_path = f"/vendors/portal/enquiries/{quote_id}"
    quote_path = f"{root}/enquiries/{quote_id}"
    approval = {"quote_amount": "150000.00", "quote_currency": "UGX", "quote_notes": "Two hours"}
    assert client.post(f"{quote_path}/confirm", headers=owner_headers).status_code == 409
    assert client.patch(provider_path, headers=provider_headers, json={"status": "ACCEPTED"}).status_code == 422
    submitted = client.patch(provider_path, headers=provider_headers, json={"status": "QUOTED", "quote_amount": "150000", "quote_notes": "Two hours"})
    assert submitted.status_code == 200, submitted.text
    assert client.post(f"{quote_path}/approve", headers=auth_headers(outsider), json=approval).status_code == 403
    assert client.post(f"/vendors/projects/{other_event.id}/enquiries/{quote_id}/approve", headers=owner_headers, json=approval).status_code == 404
    assert client.post(f"{quote_path}/approve", headers=owner_headers, json={**approval, "quote_amount": "140000"}).status_code == 409
    approved = client.post(f"{quote_path}/approve", headers=owner_headers, json=approval)
    assert approved.status_code == 200, approved.text
    assert approved.json()["approved_at"]
    assert client.patch(provider_path, headers=provider_headers, json={"status": "QUOTED", "quote_amount": "1"}).status_code == 409
    assert client.post(f"{quote_path}/confirm", headers=auth_headers(chair)).status_code == 403
    assert client.post(f"{quote_path}/confirm", headers=owner_headers).status_code == 409
    assert client.get(f"{root}/bookings", headers=owner_headers).json() == []

    shortlist = client.put(f"/projects/{event.id}/vendors/marketplace/{provider.id}", headers=owner_headers, json={})
    assert shortlist.status_code == 200, shortlist.text
    confirmation = client.post(f"{quote_path}/confirm", headers=owner_headers)
    assert confirmation.status_code == 200, confirmation.text
    assert client.post(f"{quote_path}/confirm", headers=owner_headers).json() == confirmation.json()
    result = confirmation.json()
    bookings = client.get("/vendors/portal/bookings", headers=provider_headers).json()
    assert [(item["id"], item["status"], item["enquiry_id"]) for item in bookings] == [(result["booking_id"], "booked", quote_id)]
    commitment = client.get(f"/projects/{event.id}/budget/{result['budget_item_id']}", headers=owner_headers).json()
    assert commitment["vendor_id"] == shortlist.json()["id"]
    assert commitment["booking_id"] == result["booking_id"]
    assert Decimal(commitment["committed_amount"]) == Decimal("150000")
    assert Decimal(commitment["paid_amount"]) == 0
    assert client.delete(f"/projects/{event.id}/budget/{result['budget_item_id']}", headers=owner_headers).status_code == 409
    assert client.get(f"{root}/enquiries", headers=owner_headers).json()[0]["booking_id"] == result["booking_id"]
    assert client.get(f"/vendors/portal/bookings/{result['booking_id']}/payments", headers=provider_headers).json() == []
