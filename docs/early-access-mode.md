# Ellenor Events Early Access

Ellenor Events currently supports a deliberate Early Access operating mode while
Flutterwave onboarding is pending.

## Operating modes

Set the backend-only `BILLING_MODE` environment variable to one of:

- `disabled`: Early Access. Users can register and use the planning workspace
  without checkout or payment details. No paid subscription or payment record is
  created for Early Access access.
- `sandbox`: provider testing. Checkout requires the configured sandbox provider
  and test credentials.
- `live`: paid production billing. Provider credentials, webhook verification,
  and server-side transaction verification are required.

The default is `disabled`, which fails safe while paid billing is not ready.
`PAYMENT_PROVIDER` remains a backend-only setting. It must not be exposed in the
frontend bundle. Flutterwave is the intended provider when paid billing is
enabled; the previously suspended provider is not selectable.

## Early Access access state

When billing is disabled, an event-owner customer account receives an explicit
`early_access` entitlement with metadata identifying `source=EARLY_ACCESS`, the
`access_mode`, and the reason. This is not a subscription, payment, trial, or
package purchase. It can be revoked or superseded later without rewriting
historical billing records.

Early Access does not bypass authentication, project membership, role checks,
RLS, customer-account isolation, provider/customer separation, or admin
permissions. It only supplies the temporary access grant needed by the existing
event-planning entitlement checks.

## Customer experience

While `BILLING_MODE=disabled`:

- registration does not require package selection or payment;
- Packages remains informational and does not show a working checkout action;
- Billing and Account clearly identify Early Access;
- no fabricated subscription period, payment receipt, or renewal date is shown;
- existing paid subscriptions and payment history remain unchanged.

## Enabling paid billing later

1. Configure Flutterwave sandbox credentials and the verified webhook secret in
   the backend environment only.
2. Set `BILLING_MODE=sandbox` and run a controlled test transaction.
3. Confirm callback, webhook, server-side verification, idempotency, subscription
   activation, and entitlement activation.
4. Set `BILLING_MODE=live` only after live credentials and webhook configuration
   pass readiness checks.

Switching modes does not delete Early Access grants, events, memberships,
subscriptions, payments, or entitlement history. Early Access users are not
automatically charged or converted into paid subscribers.
