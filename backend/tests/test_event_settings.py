from app.models.project_member import ProjectMember
from conftest import auth_headers, create_project_with_member, create_user


def test_event_settings_update_and_validation(client, db_session):
    owner = create_user(db_session, name="Owner")
    project = create_project_with_member(db_session, owner)
    db_session.commit()
    headers = auth_headers(owner)
    response = client.patch(
        f"/projects/{project.id}",
        headers=headers,
        json={"title": "Family Introduction", "type": "introduction", "event_date": "2027-05-22"},
    )
    assert response.status_code == 200
    assert response.json()["title"] == "Family Introduction"
    assert response.json()["type"] == "introduction"
    assert response.json()["event_date"] == "2027-05-22"
    assert client.patch(f"/projects/{project.id}", headers=headers, json={"title": None}).status_code == 422
    assert client.patch(f"/projects/{project.id}", headers=headers, json={"type": "linked"}).status_code == 422


def test_committee_cannot_invite_co_owner(client, db_session):
    owner = create_user(db_session, name="Owner")
    chair = create_user(db_session, name="Chair")
    project = create_project_with_member(db_session, owner)
    db_session.add(ProjectMember(project_id=project.id, user_id=chair.id, role="COMMITTEE_CHAIR"))
    db_session.commit()
    response = client.post("/invites", headers=auth_headers(chair), json={
        "project_id": str(project.id), "contact": "partner@example.com", "role_assigned": "PARTNER",
        "delivery_channel": "email",
    })
    assert response.status_code == 403
