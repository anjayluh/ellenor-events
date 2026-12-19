# Billing Mode and Provider Configuration

## Required configuration

`BILLING_MODE` is server-side only:

- `disabled`: current Early Access mode; no checkout or payment writes.
- `sandbox`: controlled provider testing.
- `live`: paid production billing.

Flutterwave is the intended provider. Set `PAYMENT_PROVIDER=flutterwave` only
when the required server-side credentials, webhook secret and redirect URL are
configured. `mock` is for controlled non-production QA only. The previously
suspended provider is not selectable by runtime configuration.

## Safety behavior

- Paid checkout is rejected when billing is disabled.
- Renewal checkout is rejected when billing is disabled.
- Package prices remain backend-owned.
- Provider verification remains server-side.
- Webhook and service credentials never enter frontend code or responses.
- Existing subscription and payment records remain readable and unchanged.

## Enabling Flutterwave later

1. Obtain Flutterwave sandbox credentials from the Ellenor Events account owner.
2. Configure `FLUTTERWAVE_SECRET_KEY`, `FLUTTERWAVE_WEBHOOK_SECRET`, and the
   configured redirect URL in the backend environment.
3. Set `BILLING_MODE=sandbox` and `PAYMENT_PROVIDER=flutterwave`.
4. Configure the `/billing/webhooks/flutterwave` endpoint in Flutterwave.
5. Run one controlled sandbox transaction and verify the server-side webhook,
   amount/currency checks, idempotency, subscription and entitlements.
6. Switch to `BILLING_MODE=live` only after live credentials are approved.

No provider credentials are stored in this repository.
