# Flutterwave Sandbox Readiness

## Ready in code

- `BILLING_MODE=sandbox` is an explicit operating mode.
- Flutterwave remains the intended provider.
- Amount and currency are loaded from backend package prices.
- Checkout, server-side verification, webhook verification, subscription
  activation, entitlement activation and idempotency remain in the existing
  billing service.
- `BILLING_MODE=disabled` prevents accidental checkout while onboarding is
  incomplete.

## External prerequisites

Flutterwave sandbox execution is **BLOCKED**, not passed. The Ellenor Events
account owner must provide the provider account access, configure the test
credentials and register the webhook endpoint. No secret, OTP or credential is
stored in this repository or requested in chat.

## Required controlled test

Once access is available, set `BILLING_MODE=sandbox`, configure the server-only
credentials, execute one test payment, verify the provider callback and
webhook, then confirm the subscription and entitlements. Repeat the negative,
duplicate-event and renewal cases before enabling live mode.
