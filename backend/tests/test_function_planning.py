from decimal import Decimal

import pytest

from conftest import auth_headers, create_project_with_member, create_user


@pytest.mark.parametrize(
    ("module", "payload", "summary_key"),
    [
        ("tasks", {"title": "Check the flowers"}, "total"),
        ("timeline", {"title": "Welcome", "start_at": "2027-05-01T09:00:00+03:00", "end_at": "2027-05-01T10:00:00+03:00"}, "total"),
        ("budget", {"name": "Flowers", "category": "Decor", "planned_amount": "150000"}, "total_items"),
    ],
)
def test_planning_records_remain_event_wide_or_link_to_same_event_function(client, db_session, module, payload, summary_key):
    owner = create_user(db_session)
    event = create_project_with_member(db_session, owner)
    other_event = create_project_with_member(db_session, owner)
    db_session.commit()
    headers = auth_headers(owner)

    def function_id(project_id):
        response = client.post(f"/projects/{project_id}/functions", headers=headers, json={"name": "Ceremony", "function_type": "Ceremony"})
        assert response.status_code == 201, response.text
        return response.json()["id"]

    valid = function_id(event.id)
    foreign = function_id(other_event.id)
    base = f"/projects/{event.id}/{module}"
    listing = f"{base}/items" if module == "budget" else base
    denied = client.post(base, headers=headers, json={**payload, "function_id": foreign})
    assert denied.status_code == 404
    linked = client.post(base, headers=headers, json={**payload, "function_id": valid})
    assert linked.status_code == 200, linked.text
    wide = client.post(base, headers=headers, json=payload)
    assert wide.status_code == 200, wide.text
    assert wide.json()["function_id"] is None
    assert [item["id"] for item in client.get(listing, headers=headers, params={"function_id": valid}).json()] == [linked.json()["id"]]
    assert client.get(f"{base}/summary", headers=headers).json()[summary_key] == 2
    scoped = client.get(f"{base}/summary", headers=headers, params={"function_id": valid}).json()
    assert scoped[summary_key] == 1
    if module == "budget":
        assert Decimal(scoped["total_planned"]) == Decimal("150000")
    detail = f"{base}/{linked.json()['id']}"
    assert client.patch(detail, headers=headers, json={"function_id": foreign}).status_code == 404
    cleared = client.patch(detail, headers=headers, json={"function_id": None})
    assert cleared.status_code == 200, cleared.text
    assert cleared.json()["function_id"] is None
    assert client.get(listing, headers=headers, params={"function_id": valid}).json() == []
