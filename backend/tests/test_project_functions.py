from uuid import UUID

from conftest import auth_headers, create_project_with_member, create_user

from app.models.project_guest import ProjectGuestInvitation
from test_project_guests import grant_guest_entitlements, guest_payload


def test_function_assignments_and_public_rsvps_stay_independent(client, db_session):
    owner = create_user(db_session, name="Owner")
    outsider = create_user(db_session, name="Outsider")
    project = create_project_with_member(db_session, owner)
    another_project = create_project_with_member(db_session, owner, title="Second event")
    grant_guest_entitlements(db_session, project, emails=3)
    db_session.commit()
    headers = auth_headers(owner)
    project_path = f"/projects/{project.id}"
    functions = f"{project_path}/functions"

    def create_function(name, path=functions):
        response = client.post(path, headers=headers, json={"name": name, "function_type": "Wedding", "event_date": "2027-03-01"})
        assert response.status_code == 201, response.text
        assert response.json()["event_date"] == "2027-03-01"
        return response.json()["id"]

    introduction = create_function("Kwanjula")
    ceremony = create_function("Ceremony")
    reception = create_function("Reception")
    foreign = create_function("Other event", f"/projects/{another_project.id}/functions")
    assert client.get(functions, headers=auth_headers(outsider)).status_code == 403
    assert client.get(functions).status_code == 401
    invalid_date = client.put(f"{functions}/{introduction}", headers=headers, json={
        "name": "Kwanjula", "function_type": "Introduction", "starts_at": "2027-03-01T10:30:00+03:00", "ends_at": "2027-03-01T10:00:00+03:00",
    })
    assert invalid_date.status_code == 422
    date_at_east_africa_midnight = client.put(f"{functions}/{introduction}", headers=headers, json={
        "name": "Kwanjula", "function_type": "Introduction", "starts_at": "2027-02-28T21:00:00Z",
    })
    assert date_at_east_africa_midnight.status_code == 200
    assert date_at_east_africa_midnight.json()["event_date"] == "2027-03-01"

    created = client.post(f"{project_path}/guests", headers=headers, json=guest_payload())
    assert created.status_code == 200, created.text
    guest_id = created.json()["id"]
    paths = {item: f"{functions}/{item}/guests/{guest_id}" for item in [introduction, ceremony, reception, foreign]}
    for item in [ceremony, reception]:
        assert client.put(paths[item], headers=headers, json={"prepared": True}).json()["invitation_status"] == "PREPARED"
        assert client.put(paths[item], headers=headers, json={"prepared": True}).status_code == 200
    assert client.put(paths[foreign], headers=headers, json={}).status_code == 404
    assert client.put(paths[ceremony], headers=auth_headers(outsider), json={}).status_code == 403

    send_path = f"{project_path}/guests/{guest_id}/invite"
    assert client.post(send_path, headers=headers, json={"function_ids": [introduction]}).status_code == 404
    sent = client.post(send_path, headers=headers, json={"function_ids": [ceremony]})
    assert sent.status_code == 200, sent.text
    replay = client.post(send_path, headers=headers, json={"function_ids": [ceremony]})
    assert replay.json()["already_sent"] is True
    assert replay.json()["invitation_email_usage"]["used"] == 1
    token = db_session.get(ProjectGuestInvitation, UUID(sent.json()["invitation"]["id"])).token
    public_path = f"/guest-rsvps/{token}"
    preview = client.get(public_path)
    assert preview.status_code == 200, preview.text
    assert {item["id"] for item in preview.json()["functions"]} == {ceremony}
    assert client.post(f"{public_path}/respond", json={"rsvp_status": "ATTENDING"}).status_code == 409
    for item in [introduction, reception, foreign]:
        assert client.post(f"{public_path}/functions/{item}/respond", json={"rsvp_status": "ATTENDING"}).status_code == 404
    accepted = client.post(f"{public_path}/functions/{ceremony}/respond", json={"rsvp_status": "ATTENDING"})
    assert accepted.json()["rsvp_status"] == "ATTENDING"
    ceremony_guest = client.get(f"{functions}/{ceremony}/guests", headers=headers).json()[0]
    assert ceremony_guest["attendance_status"] == "NOT_RECORDED"
    absent = client.put(paths[ceremony], headers=headers, json={"attendance_status": "ABSENT", "requirements": "Wheelchair access"})
    assert absent.json()["rsvp_status"] == "ATTENDING"
    assert absent.json()["attendance_status"] == "ABSENT"
    assert client.delete(paths[ceremony], headers=headers).status_code == 409

    second = client.post(send_path, headers=headers, json={"function_ids": [reception]})
    assert second.status_code == 200, second.text
    second_token = db_session.get(ProjectGuestInvitation, UUID(second.json()["invitation"]["id"])).token
    assert {item["id"] for item in client.get(f"/guest-rsvps/{second_token}").json()["functions"]} == {reception}
    replay_first = client.post(send_path, headers=headers, json={"function_ids": [ceremony]})
    assert replay_first.json()["invitation"]["id"] == sent.json()["invitation"]["id"]
    assert replay_first.json()["invitation_email_usage"]["used"] == 2
    declined = client.post(f"/guest-rsvps/{second_token}/functions/{reception}/respond", json={"rsvp_status": "DECLINED"})
    assert declined.json()["rsvp_status"] == "DECLINED"
    counts = client.get(f"{functions}/guest-counts", headers=headers).json()
    assert counts == {"unique_guests": 1, "functions": {
        ceremony: {"ATTENDING": 1, "DECLINED": 0, "PENDING": 0},
        reception: {"ATTENDING": 0, "DECLINED": 1, "PENDING": 0},
    }}
    assert client.get(public_path).json()["functions"][0]["rsvp_status"] == "ATTENDING"
    shared_guest = client.get(f"{project_path}/guests", headers=headers).json()[0]
    assert {item["name"]: (item["rsvp_status"], item["attendance_status"]) for item in shared_guest["functions"]} == {
        "Ceremony": ("ATTENDING", "ABSENT"),
        "Reception": ("DECLINED", "NOT_RECORDED"),
    }
    invitation = db_session.get(ProjectGuestInvitation, UUID(second.json()["invitation"]["id"]))
    invitation.status = "CANCELLED"
    db_session.commit()
    assert client.get(f"/guest-rsvps/{second_token}").status_code == 404
    assert client.post(f"/guest-rsvps/{second_token}/functions/{reception}/respond", json={"rsvp_status": "ATTENDING"}).status_code == 404
