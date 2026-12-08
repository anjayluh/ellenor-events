import hashlib
import hmac
import json
import time
from uuid import uuid4

from app.core.config import settings
from app.services.payment_provider import MorzepayProvider


class FakeResponse:
    def __init__(self, payload: dict):
        self.payload = payload

    def json(self) -> dict:
        return self.payload

    def raise_for_status(self) -> None:
        return None


def test_morzepay_checkout_uses_server_amount_and_idempotency_key(monkeypatch):
    captured: dict = {}

    def fake_post(url, *, headers, json, timeout):
        captured.update({"url": url, "headers": headers, "json": json, "timeout": timeout})
        return FakeResponse({"success": True, "data": {"url": "https://morzepay.com/c/test"}})

    monkeypatch.setattr(settings, "morzepay_api_key", "mp_test_server_only")
    monkeypatch.setattr(settings, "morzepay_base_url", "https://morzepay.test/v1")
    monkeypatch.setattr("app.services.payment_provider.httpx.post", fake_post)

    reference = "ellenor-checkout-reference"
    session = MorzepayProvider().create_checkout_session(
        transaction_id=uuid4(),
        provider_reference=reference,
        amount_minor=30000,
        currency="UGX",
        customer_email="qa@example.com",
        redirect_url="https://ellenor-events.vercel.app/billing",
        metadata={"subscription_id": "subscription-id"},
    )

    assert session.checkout_url == "https://morzepay.com/c/test"
    assert captured["url"] == "https://morzepay.test/v1/checkout/sessions"
    assert captured["headers"]["Authorization"] == "Bearer mp_test_server_only"
    assert captured["headers"]["Idempotency-Key"] == reference
    assert captured["json"]["line_items"][0]["unit_amount"] == 30000
    assert captured["json"]["reference"] == reference
    assert captured["json"]["success_url"].startswith("https://ellenor-events.vercel.app/billing?")


def test_morzepay_webhook_signature_requires_fresh_raw_body(monkeypatch):
    secret = "whsec_test_secret"
    body = json.dumps({"id": "evt-1", "event": "deposit.succeeded"}, separators=(",", ":")).encode()
    timestamp = str(int(time.time()))
    signature = hmac.new(secret.encode(), timestamp.encode() + b"." + body, hashlib.sha256).hexdigest()

    monkeypatch.setattr(settings, "morzepay_webhook_secret", secret)
    provider = MorzepayProvider()

    assert provider.verify_webhook_signature(
        {"Morzepay-Signature": f"t={timestamp},v1={signature}"},
        {},
        body,
    )
    assert not provider.verify_webhook_signature(
        {"Morzepay-Signature": f"t={timestamp},v1={signature}"},
        {},
        body + b" ",
    )


def test_morzepay_verification_uses_server_transaction_response(monkeypatch):
    captured: dict = {}

    def fake_get(url, *, headers, timeout):
        captured.update({"url": url, "headers": headers, "timeout": timeout})
        return FakeResponse(
            {
                "success": True,
                "data": {
                    "id": "txn-verified",
                    "status": "success",
                    "amount": "30000.00",
                    "currency": "UGX",
                    "reference": "ellenor-reference",
                },
            }
        )

    monkeypatch.setattr(settings, "morzepay_api_key", "mp_test_server_only")
    monkeypatch.setattr(settings, "morzepay_base_url", "https://morzepay.test/v1")
    monkeypatch.setattr("app.services.payment_provider.httpx.get", fake_get)

    verified = MorzepayProvider().verify_transaction(
        provider_transaction_id="txn-verified",
        provider_reference="ellenor-reference",
        webhook_payload={},
    )

    assert captured["url"] == "https://morzepay.test/v1/transactions/txn-verified"
    assert captured["headers"]["Authorization"] == "Bearer mp_test_server_only"
    assert verified.provider_transaction_id == "txn-verified"
    assert verified.provider_reference == "ellenor-reference"
    assert verified.status == "SUCCESSFUL"
    assert verified.amount_minor == 30000
    assert verified.currency == "UGX"
