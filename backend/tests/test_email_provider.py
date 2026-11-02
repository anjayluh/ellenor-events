import sys
from types import SimpleNamespace
from uuid import uuid4

import httpx

from app.core.config import settings
from app.services.email_provider import EmailDeliveryError, GmailSmtpProvider, ResendEmailProvider, get_email_provider
from app.services.email_service import text_to_html


def test_email_html_escapes_content_and_links_public_urls():
    rendered = text_to_html("Hello <script>alert(1)</script>\n\nhttps://ellenor-events.vercel.app/guest-rsvp/test")

    assert "<script>" not in rendered
    assert "&lt;script&gt;" in rendered
    assert 'href="https://ellenor-events.vercel.app/guest-rsvp/test"' in rendered
    assert "Ellenor Events" in rendered


def test_mock_email_provider_is_available_outside_production():
    provider = get_email_provider("mock")

    result = provider.send(
        notification_id=uuid4(),
        recipient="qa@example.com",
        subject="QA",
        text_body="Hello",
        html_body="<p>Hello</p>",
    )

    assert result.accepted is True
    assert result.provider_message_id.startswith("mock-")


def test_mock_email_provider_is_rejected_in_production(monkeypatch):
    monkeypatch.setattr(settings, "environment", "production")

    try:
        get_email_provider("mock")
    except EmailDeliveryError as exc:
        assert "not allowed" in str(exc)
    else:
        raise AssertionError("production must reject mock email delivery")


def test_resend_provider_sends_branded_payload_with_idempotency(monkeypatch):
    monkeypatch.setattr(settings, "resend_api_key", "test-key")
    captured: dict[str, object] = {}

    def fake_post(url, *, headers, json, timeout):
        captured.update(url=url, headers=headers, json=json, timeout=timeout)
        return httpx.Response(200, json={"id": "re_123"}, request=httpx.Request("POST", url))

    monkeypatch.setattr("app.services.email_provider.httpx.post", fake_post)
    notification_id = uuid4()
    result = ResendEmailProvider().send(
        notification_id=notification_id,
        recipient="qa@example.com",
        subject="Invitation",
        text_body="Hello",
        html_body="<p>Hello</p>",
    )

    assert result.accepted is True
    assert result.provider_message_id == "re_123"
    assert captured["headers"]["Idempotency-Key"] == str(notification_id)
    assert captured["json"]["to"] == ["qa@example.com"]


def test_resend_provider_fails_closed_without_key():
    settings.resend_api_key = None

    try:
        ResendEmailProvider().send(
            notification_id=uuid4(),
            recipient="qa@example.com",
            subject="Invitation",
            text_body="Hello",
            html_body="<p>Hello</p>",
        )
    except EmailDeliveryError as exc:
        assert "not configured" in str(exc)
    else:
        raise AssertionError("Resend delivery must require an API key")


def test_gmail_provider_builds_branded_message_without_network(monkeypatch):
    monkeypatch.setattr(settings, "smtp_username", "ellenoreventsug@gmail.com")
    monkeypatch.setattr(settings, "smtp_password", "app-password")
    monkeypatch.setattr(settings, "email_from_name", "Ellenor Events")
    monkeypatch.setattr(settings, "email_from_address", "ellenoreventsug@gmail.com")
    provider = GmailSmtpProvider()
    captured = {}

    async def fake_send(message):
        captured["message"] = message

    monkeypatch.setattr(provider, "_send_async", fake_send)
    notification_id = uuid4()
    result = provider.send(
        notification_id=notification_id,
        recipient="qa@example.com",
        subject="Welcome",
        text_body="Hello",
        html_body="<p>Hello</p>",
    )

    assert result.accepted is True
    assert result.provider_message_id == f"smtp-{notification_id}"
    assert captured["message"]["From"] == "Ellenor Events <ellenoreventsug@gmail.com>"
    assert captured["message"]["To"] == "qa@example.com"
    assert captured["message"]["Message-ID"] == f"<{notification_id}@ellenor.events>"


def test_gmail_provider_uses_starttls_and_certificate_validation(monkeypatch):
    monkeypatch.setattr(settings, "smtp_username", "ellenoreventsug@gmail.com")
    monkeypatch.setattr(settings, "smtp_password", "app-password")
    captured = {}

    async def fake_send(message, **kwargs):
        captured.update(kwargs)

    monkeypatch.setitem(sys.modules, "aiosmtplib", SimpleNamespace(send=fake_send))
    GmailSmtpProvider().send(
        notification_id=uuid4(),
        recipient="qa@example.com",
        subject="Welcome",
        text_body="Hello",
        html_body="<p>Hello</p>",
    )

    assert captured["hostname"] == "smtp.gmail.com"
    assert captured["port"] == 587
    assert captured["start_tls"] is True
    assert captured["validate_certs"] is True


def test_gmail_provider_requires_server_credentials(monkeypatch):
    monkeypatch.setattr(settings, "smtp_username", None)
    monkeypatch.setattr(settings, "smtp_password", None)
    monkeypatch.setattr(settings, "email_from_address", None)

    try:
        GmailSmtpProvider().send(
            notification_id=uuid4(),
            recipient="qa@example.com",
            subject="Welcome",
            text_body="Hello",
            html_body="<p>Hello</p>",
        )
    except EmailDeliveryError as exc:
        assert exc.retryable is False
        assert "not configured" in str(exc)
    else:
        raise AssertionError("Gmail delivery must require server credentials")
