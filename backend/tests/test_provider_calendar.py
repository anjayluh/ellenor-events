from datetime import datetime, timedelta, timezone

from app.models.vendor_portal import VendorProfile

from conftest import auth_headers, create_project_with_member, create_user


def test_provider_booking_context_and_calendar_export(client, db_session):
    owner = create_user(db_session, name="Owner", email="calendar-owner@example.com")
    provider = create_user(db_session, name="Provider", email="calendar-provider@example.com")
    provider.account_type = "SERVICE_PROVIDER"
    project = create_project_with_member(db_session, owner, title="Calendar Test Event")
    db_session.add(
        VendorProfile(
            user_id=provider.id,
            business_name="Calendar Provider",
            category="Photography",
            status="active",
        )
    )
    db_session.commit()

    starts_at = datetime.now(timezone.utc) + timedelta(days=2)
    booking = client.post(
        f"/vendors/projects/{project.id}/bookings",
        headers=auth_headers(owner),
        json={
            "vendor_user_id": str(provider.id),
            "meeting_requested_at": starts_at.isoformat(),
            "meeting_notes": "Review the ceremony photography plan.",
        },
    )

    assert booking.status_code == 200
    booking_id = booking.json()["id"]
    assert booking.json()["project_title"] == "Calendar Test Event"

    provider_bookings = client.get("/vendors/portal/bookings", headers=auth_headers(provider))
    assert provider_bookings.status_code == 200
    assert provider_bookings.json()[0]["project_title"] == "Calendar Test Event"

    calendar = client.get(f"/vendors/portal/bookings/{booking_id}/calendar.ics", headers=auth_headers(provider))
    assert calendar.status_code == 200
    assert calendar.headers["content-type"].startswith("text/calendar")
    assert "attachment" in calendar.headers["content-disposition"]
    assert "BEGIN:VCALENDAR" in calendar.text
    assert "SUMMARY:Ellenor Events · Calendar Test Event" in calendar.text
    assert "DESCRIPTION:Review the ceremony photography plan." in calendar.text


def test_calendar_export_requires_a_scheduled_provider_meeting(client, db_session):
    owner = create_user(db_session, name="Owner", email="calendar-unscheduled-owner@example.com")
    provider = create_user(db_session, name="Provider", email="calendar-unscheduled-provider@example.com")
    provider.account_type = "SERVICE_PROVIDER"
    project = create_project_with_member(db_session, owner, title="Unscheduled Event")
    db_session.add(
        VendorProfile(
            user_id=provider.id,
            business_name="Unscheduled Provider",
            category="Catering",
            status="active",
        )
    )
    db_session.commit()

    booking = client.post(
        f"/vendors/projects/{project.id}/bookings",
        headers=auth_headers(owner),
        json={"vendor_user_id": str(provider.id)},
    )
    assert booking.status_code == 200

    calendar = client.get(
        f"/vendors/portal/bookings/{booking.json()['id']}/calendar.ics",
        headers=auth_headers(provider),
    )
    assert calendar.status_code == 409
