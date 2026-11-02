import asyncio
from email.message import EmailMessage
from email.utils import formataddr
from dataclasses import dataclass
from typing import Protocol
from uuid import UUID

import httpx

from app.core.config import settings


class EmailDeliveryError(RuntimeError):
    """Raised when an email provider cannot accept a message."""

    def __init__(self, message: str, *, retryable: bool = True):
        super().__init__(message)
        self.retryable = retryable


@dataclass(frozen=True)
class EmailDeliveryResult:
    accepted: bool
    provider_message_id: str | None = None
    error: str | None = None
    retryable: bool = True


class EmailProvider(Protocol):
    name: str

    def send(
        self,
        *,
        notification_id: UUID,
        recipient: str,
        subject: str,
        text_body: str,
        html_body: str,
    ) -> EmailDeliveryResult:
        ...


class ResendEmailProvider:
    name = "resend"

    def send(
        self,
        *,
        notification_id: UUID,
        recipient: str,
        subject: str,
        text_body: str,
        html_body: str,
    ) -> EmailDeliveryResult:
        if not settings.resend_api_key:
            raise EmailDeliveryError("Email delivery is not configured")
        payload = {
            "from": settings.resend_from_email,
            "to": [recipient],
            "subject": subject,
            "text": text_body,
            "html": html_body,
        }
        try:
            response = httpx.post(
                f"{settings.resend_api_base_url.rstrip('/')}/emails",
                headers={
                    "Authorization": f"Bearer {settings.resend_api_key}",
                    "Content-Type": "application/json",
                    "Idempotency-Key": str(notification_id),
                },
                json=payload,
                timeout=settings.email_delivery_timeout_seconds,
            )
            response.raise_for_status()
            response_data = response.json()
        except httpx.HTTPStatusError as exc:
            retryable = exc.response.status_code == 429 or exc.response.status_code >= 500
            raise EmailDeliveryError("Email provider rejected the message", retryable=retryable) from exc
        except (httpx.HTTPError, ValueError) as exc:
            raise EmailDeliveryError("Email provider could not be reached") from exc

        provider_message_id = response_data.get("id")
        if not provider_message_id:
            raise EmailDeliveryError("Email provider returned an incomplete response")
        return EmailDeliveryResult(accepted=True, provider_message_id=str(provider_message_id))


class GmailSmtpProvider:
    name = "gmail"

    def _message(
        self,
        *,
        notification_id: UUID,
        recipient: str,
        subject: str,
        text_body: str,
        html_body: str,
    ) -> EmailMessage:
        sender = settings.email_from_address or settings.smtp_username
        if not settings.smtp_username or not settings.smtp_password or not sender:
            raise EmailDeliveryError("Gmail SMTP email delivery is not configured", retryable=False)

        message = EmailMessage()
        message["From"] = formataddr((settings.email_from_name, sender))
        message["To"] = recipient
        message["Subject"] = subject
        message["Message-ID"] = f"<{notification_id}@ellenor.events>"
        message.set_content(text_body)
        message.add_alternative(html_body, subtype="html")
        return message

    async def _send_async(self, message: EmailMessage) -> None:
        try:
            import aiosmtplib
        except ImportError as exc:
            raise EmailDeliveryError("Gmail SMTP support is not installed", retryable=False) from exc

        try:
            await aiosmtplib.send(
                message,
                hostname=settings.smtp_host,
                port=settings.smtp_port,
                username=settings.smtp_username,
                password=settings.smtp_password,
                start_tls=settings.smtp_use_tls,
                validate_certs=True,
                timeout=settings.email_delivery_timeout_seconds,
            )
        except Exception as exc:
            error_name = type(exc).__name__
            permanent_errors = {
                "SMTPAuthenticationError",
                "SMTPRecipientsRefused",
                "SMTPDataError",
                "SMTPHeloError",
                "SMTPNotSupportedError",
            }
            retryable = error_name not in permanent_errors and not isinstance(exc, ValueError)
            if retryable:
                raise EmailDeliveryError("Gmail SMTP could not be reached", retryable=True) from exc
            raise EmailDeliveryError("Gmail SMTP rejected the message", retryable=False) from exc

    def send(
        self,
        *,
        notification_id: UUID,
        recipient: str,
        subject: str,
        text_body: str,
        html_body: str,
    ) -> EmailDeliveryResult:
        message = self._message(
            notification_id=notification_id,
            recipient=recipient,
            subject=subject,
            text_body=text_body,
            html_body=html_body,
        )
        asyncio.run(self._send_async(message))
        return EmailDeliveryResult(accepted=True, provider_message_id=f"smtp-{notification_id}")


class MockEmailProvider:
    name = "mock"

    def send(
        self,
        *,
        notification_id: UUID,
        recipient: str,
        subject: str,
        text_body: str,
        html_body: str,
    ) -> EmailDeliveryResult:
        return EmailDeliveryResult(accepted=True, provider_message_id=f"mock-{notification_id}")


def get_email_provider(provider: str | None = None) -> EmailProvider:
    provider_name = (provider or settings.email_provider).lower()
    if provider_name == "mock":
        if settings.is_production:
            raise EmailDeliveryError("Mock email delivery is not allowed in production")
        return MockEmailProvider()
    if provider_name == "resend":
        return ResendEmailProvider()
    if provider_name == "gmail":
        return GmailSmtpProvider()
    raise EmailDeliveryError(f"Unsupported email provider: {provider_name}")
