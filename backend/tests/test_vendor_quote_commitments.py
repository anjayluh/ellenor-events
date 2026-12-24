from decimal import Decimal

from app.models.project_member import ProjectMember
from app.models.vendor_portal import VendorProfile

from conftest import auth_headers, create_project_with_member, create_user
from test_project_vendors import add_vendor_entitlement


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
