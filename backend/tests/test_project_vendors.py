from uuid import UUID

from sqlalchemy.orm import Session
from app.core.config import settings

from app.models.budget import ProjectBudgetItem
from app.models.project_member import ProjectMember
from app.models.vendor import Vendor
from app.models.vendor_portal import VendorProfile
from app.services.entitlement_service import create_entitlement, ensure_early_access_entitlement

from conftest import auth_headers, create_project_with_member, create_user


def add_vendor_entitlement(db: Session, project, *, quantity: int | None = 20):
    return create_entitlement(db, project.customer_account_id, "vendors_per_event", quantity=quantity, metadata={"source": "MARKETING", "test": True})


def test_account_supplier_directory_reuses_identity_without_sharing_event_details(client, db_session):
    owner = create_user(db_session)
    outsider = create_user(db_session)
    first = create_project_with_member(db_session, owner)
    second = create_project_with_member(db_session, owner)
    other = create_project_with_member(db_session, outsider)
    add_vendor_entitlement(db_session, first)
    add_vendor_entitlement(db_session, other)
    db_session.commit()
    headers = auth_headers(owner)
    created = client.post(f"/projects/{first.id}/vendors", headers=headers, json={
        "name": "Pearl Gardens", "category": "VENUE", "notes": "Private event agreement"
    })
    assert created.status_code == 200, created.text
    identity = created.json()["supplier_identity_id"]
    assert identity
    aliases = client.put(f"/projects/{first.id}/vendors/supplier-directory/{identity}/aliases", headers=headers,
                         json={"aliases": ["Pearl Gardens Kampala"]})
    assert aliases.status_code == 200, aliases.text
    directory = client.get(f"/projects/{second.id}/vendors/supplier-directory?q=Kampala", headers=headers)
    assert directory.status_code == 200
    assert directory.json()[0]["id"] == identity
    assert "notes" not in directory.json()[0]
    assert client.post(f"/projects/{first.id}/vendors", headers=headers, json={"name": "PEARL GARDENS", "category": "VENUE"}).status_code == 409
    reused = client.post(f"/projects/{second.id}/vendors", headers=headers, json={
        "name": "Ignored", "category": "OTHER", "supplier_identity_id": identity
    })
    assert reused.status_code == 200, reused.text
    assert reused.json()["name"] == "Pearl Gardens"
    assert reused.json()["notes"] is None
    assert client.get(f"/projects/{other.id}/vendors/supplier-directory", headers=auth_headers(outsider)).json() == []
    assert client.post(f"/projects/{other.id}/vendors", headers=auth_headers(outsider), json={
        "name": "Pearl Gardens", "category": "VENUE", "supplier_identity_id": identity
    }).status_code == 404


def test_supplier_claim_requires_verified_matching_email_and_preserves_event(client, db_session, monkeypatch):
    import re
    from types import SimpleNamespace

    import pytest
    from fastapi import HTTPException
    from app.api.dependencies import CurrentUser
    from app.models.vendor import SupplierClaimInvite, SupplierIdentity
    from app.services.supplier_claims import accept_supplier_claim, send_supplier_claim

    owner = create_user(db_session)
    provider = create_user(db_session)
    provider.account_type = "SERVICE_PROVIDER"
    db_session.add(VendorProfile(user_id=provider.id, business_name="Provider", category="VENUE", status="active"))
    project = create_project_with_member(db_session, owner)
    add_vendor_entitlement(db_session, project)
    db_session.commit()
    created = client.post(f"/projects/{project.id}/vendors", headers=auth_headers(owner), json={"name": "Private Hall", "category": "VENUE"}).json()
    vendor = db_session.get(Vendor, UUID(created["id"]))
    messages = []
    def send(**message):
        messages.append(message)
        return SimpleNamespace(accepted=True)
    monkeypatch.setattr("app.services.supplier_claims.get_email_provider", lambda: SimpleNamespace(send=send))
    send_supplier_claim(db_session, project, vendor, owner.id, provider.email)
    token = re.search(r"#token=([A-Za-z0-9_-]+)", messages[0]["text_body"]).group(1)
    monkeypatch.setattr(settings, "auth_provider", "supabase")
    monkeypatch.setattr(settings, "supabase_url", "https://test.example.com")
    monkeypatch.setattr(settings, "supabase_anon_key", "test-key")
    monkeypatch.setattr("app.services.supplier_claims.resolve_supabase_user_from_token", lambda bearer: (provider.id, {
        "email": "wrong@example.com", "email_confirmed_at": "verified"
    }))
    with pytest.raises(HTTPException) as error:
        accept_supplier_claim(db_session, CurrentUser(provider), "test", token)
    assert error.value.status_code == 403
    monkeypatch.setattr("app.services.supplier_claims.resolve_supabase_user_from_token", lambda bearer: (provider.id, {
        "email": provider.email, "email_confirmed_at": "verified"
    }))
    accept_supplier_claim(db_session, CurrentUser(provider), "test", token)
    db_session.refresh(vendor)
    assert vendor.provider_user_id == provider.id
    assert db_session.get(SupplierIdentity, vendor.supplier_identity_id).provider_user_id == provider.id
    assert db_session.query(ProjectMember).filter_by(project_id=project.id, user_id=provider.id).count() == 0
    assert db_session.query(SupplierClaimInvite).filter_by(claimed_by=provider.id).count() == 1
    with pytest.raises(HTTPException) as replay:
        accept_supplier_claim(db_session, CurrentUser(provider), "test", token)
    assert replay.value.status_code == 404


def test_admin_supplier_merge_preserves_event_records_and_rejects_conflicts(client, db_session):
    from app.models.staff_member import StaffMember
    from app.models.vendor import SupplierIdentity

    owner = create_user(db_session)
    admin = create_user(db_session)
    db_session.add(StaffMember(user_id=admin.id, role="SUPER_ADMIN", status="active", permissions_json={"permissions": []}))
    first = create_project_with_member(db_session, owner)
    second = create_project_with_member(db_session, owner)
    add_vendor_entitlement(db_session, first)
    db_session.commit()
    headers = auth_headers(owner)
    original = client.post(f"/projects/{first.id}/vendors", headers=headers, json={"name": "Pearl Hall", "category": "VENUE"}).json()
    duplicate = client.post(f"/projects/{second.id}/vendors", headers=headers, json={"name": "Pearl Gardens Hall", "category": "VENUE", "create_distinct_identity": True}).json()
    pair = {"source_id": duplicate["supplier_identity_id"], "target_id": original["supplier_identity_id"]}
    assert client.post("/admin/supplier-identities/merge", headers=headers, json=pair).status_code == 403
    result = client.post("/admin/supplier-identities/merge", headers=auth_headers(admin), json=pair)
    assert result.status_code == 200, result.text
    db_session.expire_all()
    assert db_session.get(Vendor, UUID(duplicate["id"])).name == "Pearl Gardens Hall"
    assert str(db_session.get(Vendor, UUID(duplicate["id"])).supplier_identity_id) == pair["target_id"]
    assert str(db_session.get(SupplierIdentity, UUID(pair["source_id"])).merged_into_id) == pair["target_id"]
    assert client.post("/admin/supplier-identities/merge", headers=auth_headers(admin), json=pair).status_code == 404


def test_supplier_duplicate_review_is_event_scoped_and_never_merges(client, db_session):
    owner = create_user(db_session)
    event = create_project_with_member(db_session, owner)
    another = create_project_with_member(db_session, owner)
    add_vendor_entitlement(db_session, event)
    add_vendor_entitlement(db_session, another)
    db_session.commit()
    root = f"/projects/{event.id}/vendors"
    headers = auth_headers(owner)
    payload = {"name": "Kalánoga  Gardens", "category": "VENUE", "phone": "0772 123 456"}
    original = client.post(root, headers=headers, json=payload)
    assert original.status_code == 200
    assert original.json()["name"] == "Kalánoga  Gardens"
    original_id = original.json()["id"]
    alternate = {**payload, "name": "  KALANOGA-GARDENS", "phone": "+256 772 123 456"}
    assert client.post(root, headers=headers, json=alternate).status_code == 409
    review = client.post(f"{root}/matches", headers=headers, json=alternate).json()
    assert [(item["id"], item["outcome"]) for item in review] == [(original_id, "EXACT")]
    assert "Same phone" in review[0]["signals"]
    similar = {**alternate, "name": "Kalanoga Catering", "category": "CATERING"}
    assert client.post(f"{root}/matches", headers=headers, json=similar).json()[0]["outcome"] == "POSSIBLE"
    assert client.post(f"/projects/{another.id}/vendors/matches", headers=headers, json=alternate).json() == []
    distinct = client.post(root, headers=headers, json={**similar, "reviewed_match_ids": [original_id]})
    assert distinct.status_code == 200
    assert distinct.json()["id"] != original_id
    assert client.post(root, headers=headers, json={**similar, "reviewed_match_ids": [original_id]}).status_code == 409


def test_authorized_member_can_list_vendors_and_outsider_is_denied(client, db_session: Session):
    owner = create_user(db_session, name="Owner")
    outsider = create_user(db_session, name="Outsider")
    project = create_project_with_member(db_session, owner, title="Vendor Wedding")
    db_session.add(Vendor(project_id=project.id, name="Pearl Decor", category="DECOR", status="SHORTLISTED"))
    db_session.commit()

    visible = client.get(f"/projects/{project.id}/vendors", headers=auth_headers(owner))
    hidden = client.get(f"/projects/{project.id}/vendors", headers=auth_headers(outsider))

    assert visible.status_code == 200
    assert visible.json()[0]["name"] == "Pearl Decor"
    assert hidden.status_code == 403


def test_vendor_crud_search_filter_detail_and_budget_derived_summary(client, db_session: Session):
    owner = create_user(db_session, name="Owner")
    project = create_project_with_member(db_session, owner, title="Vendor Flow Wedding")
    add_vendor_entitlement(db_session, project, quantity=3)
    db_session.commit()
    headers = auth_headers(owner)

    created = client.post(
        f"/projects/{project.id}/vendors",
        headers=headers,
        json={
            "name": "Elegant Decor House",
            "category": "Decor",
            "contact_person": "Amina",
            "phone": "+256700111222",
            "email": "decor@example.com",
            "website": "https://decor.example.com",
            "service_description": "Stage, reception flowers, and backdrop.",
            "status": "contacted",
            "notes": "Purple and gold theme",
        },
    )
    assert created.status_code == 200
    vendor = created.json()
    assert vendor["category"] == "DECOR"
    assert vendor["status"] == "CONTACTED"
    assert vendor["financial_summary"]["outstanding_total"] == "0.00"

    db_session.add(
        ProjectBudgetItem(
            project_id=project.id,
            vendor_id=UUID(vendor["id"]),
            name="Decor package",
            category="Decor",
            planned_amount=1200000,
            committed_amount=1000000,
            actual_amount=900000,
            paid_amount=300000,
            status="PARTIALLY_PAID",
        )
    )
    db_session.commit()

    filtered = client.get(f"/projects/{project.id}/vendors?search=amina&category=Decor&status=CONTACTED&outstanding=true", headers=headers)
    assert filtered.status_code == 200
    assert [item["id"] for item in filtered.json()] == [vendor["id"]]
    assert filtered.json()[0]["financial_summary"]["outstanding_total"] == "600000.00"

    detail = client.get(f"/projects/{project.id}/vendors/{vendor['id']}", headers=headers)
    assert detail.status_code == 200
    assert detail.json()["contact_person"] == "Amina"
    assert detail.json()["budget_items"][0]["name"] == "Decor package"

    updated = client.patch(
        f"/projects/{project.id}/vendors/{vendor['id']}",
        headers=headers,
        json={"status": "CONFIRMED", "address": "Kampala", "event_day_contact": "Amina setup lead"},
    )
    assert updated.status_code == 200
    assert updated.json()["status"] == "CONFIRMED"
    assert updated.json()["address"] == "Kampala"

    summary = client.get(f"/projects/{project.id}/vendors/summary", headers=headers)
    assert summary.status_code == 200
    assert summary.json()["total"] == 1
    assert summary.json()["confirmed"] == 1
    assert summary.json()["needs_attention"] == 0
    assert summary.json()["with_outstanding_balance"] == 1
    assert summary.json()["outstanding_balance"] == "600000.00"
    assert summary.json()["planned_total"] == "1200000.00"
    assert summary.json()["actual_total"] == "900000.00"
    assert summary.json()["vendor_usage"] == {"key": "vendors_per_event", "label": "Vendors", "used": 1, "limit": 3, "remaining": 2}

    blocked_delete = client.delete(f"/projects/{project.id}/vendors/{vendor['id']}", headers=headers)
    assert blocked_delete.status_code == 409

    budget_item = db_session.query(ProjectBudgetItem).filter_by(vendor_id=UUID(vendor["id"])).one()
    db_session.delete(budget_item)
    db_session.commit()
    deleted = client.delete(f"/projects/{project.id}/vendors/{vendor['id']}", headers=headers)
    assert deleted.status_code == 200
    assert db_session.query(Vendor).filter_by(id=UUID(vendor["id"])).first() is None


def test_vendor_creation_requires_vendor_entitlement(client, db_session: Session):
    owner = create_user(db_session, name="Owner")
    project = create_project_with_member(db_session, owner, title="No Vendor Package")
    db_session.commit()

    response = client.post(
        f"/projects/{project.id}/vendors",
        headers=auth_headers(owner),
        json={"name": "Sound Team", "category": "PA_SOUND"},
    )

    assert response.status_code == 402
    assert response.json()["detail"]["code"] == "VENDOR_ENTITLEMENT_REQUIRED"


def test_vendor_summary_remains_readable_without_a_package(client, db_session: Session, monkeypatch):
    monkeypatch.setattr(settings, "billing_mode", "enabled")
    owner = create_user(db_session)
    project = create_project_with_member(db_session, owner)
    db_session.commit()
    headers = auth_headers(owner)
    summary = client.get(f"/projects/{project.id}/vendors/summary", headers=headers)
    assert summary.status_code == 200
    assert summary.json()["vendor_usage"]["limit"] == 0
    assert client.post(f"/projects/{project.id}/vendors", headers=headers, json={"name": "Sound Team", "category": "PA_SOUND"}).status_code == 402


def test_vendor_creation_honors_existing_early_access_grant_only_when_billing_is_disabled(client, db_session: Session, monkeypatch):
    owner = create_user(db_session, name="Owner")
    project = create_project_with_member(db_session, owner, title="Early Access Wedding")
    monkeypatch.setattr(settings, "billing_mode", "disabled")
    ensure_early_access_entitlement(db_session, project.customer_account_id)
    db_session.commit()

    def add_vendor(name):
        return client.post(f"/projects/{project.id}/vendors", headers=auth_headers(owner), json={"name": name, "category": "DECOR"})

    created = add_vendor("Early Access Decor")
    assert created.status_code == 200
    assert created.json()["name"] == "Early Access Decor"
    monkeypatch.setattr(settings, "billing_mode", "sandbox")
    assert add_vendor("Paid Mode Decor").status_code == 402


def test_vendor_creation_rejects_exhausted_entitlement(client, db_session: Session):
    owner = create_user(db_session, name="Owner")
    project = create_project_with_member(db_session, owner, title="Limited Vendor Wedding")
    add_vendor_entitlement(db_session, project, quantity=1)
    db_session.add(Vendor(project_id=project.id, name="Existing Decor", category="DECOR", status="CONFIRMED"))
    db_session.commit()

    response = client.post(
        f"/projects/{project.id}/vendors",
        headers=auth_headers(owner),
        json={"name": "Second Decor", "category": "DECOR"},
    )

    assert response.status_code == 402
    assert response.json()["detail"]["code"] == "VENDOR_ENTITLEMENT_REQUIRED"


def test_vendor_validation_rejects_invalid_category_status_and_email(client, db_session: Session):
    owner = create_user(db_session, name="Owner")
    project = create_project_with_member(db_session, owner, title="Validation Vendor Wedding")
    add_vendor_entitlement(db_session, project)
    db_session.commit()
    headers = auth_headers(owner)

    invalid_category = client.post(f"/projects/{project.id}/vendors", headers=headers, json={"name": "Mystery Studio", "category": "Unknown Service"})
    invalid_status = client.post(f"/projects/{project.id}/vendors", headers=headers, json={"name": "Photo Studio", "category": "PHOTOGRAPHY", "status": "won"})
    invalid_email = client.post(f"/projects/{project.id}/vendors", headers=headers, json={"name": "Cake Studio", "category": "CAKE", "email": "not-email"})

    assert invalid_category.status_code == 422
    assert invalid_status.status_code == 422
    assert invalid_email.status_code == 422


def test_cross_project_vendor_access_is_rejected(client, db_session: Session):
    owner = create_user(db_session, name="Owner")
    other_owner = create_user(db_session, name="Other Owner")
    project = create_project_with_member(db_session, owner, title="Protected Vendors")
    other_project = create_project_with_member(db_session, other_owner, title="Other Vendors")
    add_vendor_entitlement(db_session, project)
    add_vendor_entitlement(db_session, other_project)
    vendor = Vendor(project_id=project.id, name="Hidden Caterer", category="CATERING", status="SHORTLISTED")
    db_session.add(vendor)
    db_session.commit()

    wrong_project = client.patch(
        f"/projects/{other_project.id}/vendors/{vendor.id}",
        headers=auth_headers(other_owner),
        json={"name": "Tampered"},
    )
    outsider_delete = client.delete(f"/projects/{project.id}/vendors/{vendor.id}", headers=auth_headers(other_owner))

    assert wrong_project.status_code == 404
    assert outsider_delete.status_code == 403


def test_committee_member_needs_vendor_permission_for_mutation(client, db_session: Session):
    owner = create_user(db_session, name="Owner")
    committee = create_user(db_session, name="Committee")
    project = create_project_with_member(db_session, owner, title="Permission Vendor Wedding")
    add_vendor_entitlement(db_session, project)
    db_session.add(ProjectMember(project_id=project.id, user_id=committee.id, role="COMMITTEE_MEMBER", permissions_level=None, permissions_json={"permissions": ["vendors.manage"]}))
    db_session.commit()

    response = client.post(
        f"/projects/{project.id}/vendors",
        headers=auth_headers(committee),
        json={"name": "Hair Studio", "category": "MAKEUP_BEAUTY"},
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Hair Studio"


def test_marketplace_shortlist_is_private_idempotent_and_preserves_snapshot(client, db_session):
    owner = create_user(db_session)
    outsider = create_user(db_session)
    provider = create_user(db_session)
    provider.account_type = "SERVICE_PROVIDER"
    event = create_project_with_member(db_session, owner)
    add_vendor_entitlement(db_session, event, quantity=2)
    profile = VendorProfile(user_id=provider.id, business_name="Pearl Studio", category="Photography", status="active")
    db_session.add(profile)
    db_session.commit()
    root = f"/projects/{event.id}/vendors"
    owner_headers = auth_headers(owner)
    manual = client.post(root, headers=owner_headers, json={"name": "Pearl Studio", "category": "PHOTOGRAPHY"})
    assert manual.status_code == 200, manual.text
    assert manual.json()["provider_user_id"] is None
    path = f"{root}/marketplace/{provider.id}"
    assert client.put(path, headers=auth_headers(outsider), json={}).status_code == 403
    linked = client.put(path, headers=owner_headers, json={})
    assert linked.status_code == 200, linked.text
    assert linked.json()["id"] != manual.json()["id"]
    assert linked.json()["provider_user_id"] == str(provider.id)
    profile.business_name = "New Studio Name"
    db_session.commit()
    repeated = client.put(path, headers=owner_headers, json={})
    assert (repeated.json()["id"], repeated.json()["name"]) == (linked.json()["id"], "Pearl Studio")
    assert len(client.get(root, headers=owner_headers).json()) == 2


def test_one_supplier_can_serve_several_functions_without_cross_event_links(client, db_session):
    owner = create_user(db_session)
    viewer = create_user(db_session)
    event = create_project_with_member(db_session, owner)
    other_event = create_project_with_member(db_session, owner)
    add_vendor_entitlement(db_session, event)
    db_session.add(ProjectMember(project_id=event.id, user_id=viewer.id, role="FAMILY_VIEWER", budget_visibility_mode="NO_ACCESS"))
    db_session.commit()
    headers = auth_headers(owner)

    def add_function(project_id, name):
        result = client.post(f"/projects/{project_id}/functions", headers=headers, json={"name": name, "function_type": "Ceremony"})
        assert result.status_code == 201, result.text
        return result.json()["id"]

    first, second, unrelated = add_function(event.id, "Introduction"), add_function(event.id, "Reception"), add_function(other_event.id, "Other")
    supplier = client.post(f"/projects/{event.id}/vendors", headers=headers, json={"name": "Pearl Decor", "category": "DECOR"})
    path = f"/projects/{event.id}/vendors/{supplier.json()['id']}/functions"
    assert client.put(path, headers=auth_headers(viewer), json={"function_ids": [first]}).status_code == 403
    assert client.put(path, headers=headers, json={"function_ids": [first, unrelated]}).status_code == 404
    assert client.get(path, headers=headers).json() == {"function_ids": []}
    selection = client.put(path, headers=headers, json={"function_ids": [first, second, first]})
    assert selection.status_code == 200, selection.text
    assert set(selection.json()["function_ids"]) == {first, second}
    assert set(client.get(path, headers=auth_headers(viewer)).json()["function_ids"]) == {first, second}
    assert client.put(path, headers=headers, json={"function_ids": []}).json() == {"function_ids": []}
