# Early Access Operating Mode

## Purpose

Early Access lets customers use the Ellenor Events planning workspace while
Flutterwave onboarding is incomplete. It is a real access mode, not a trial,
subscription, payment, or fabricated purchase.

## Modes

| `BILLING_MODE` | Meaning | Checkout | Access |
| --- | --- | --- | --- |
| `disabled` | Early Access | Disabled with a clear customer message | Explicit `early_access` entitlement |
| `sandbox` | Provider QA | Enabled for configured test provider | Verified subscription/entitlements |
| `live` | Paid production | Enabled for configured live provider | Verified subscription/entitlements |

The default is `disabled` so a deployment without paid-provider credentials
fails safe. `PAYMENT_PROVIDER` and all provider secrets remain backend-only.

## Early Access rules

- New event-owner accounts receive an `early_access` account entitlement when
  billing is disabled.
- The grant has unlimited quantity and metadata identifying `source=EARLY_ACCESS`
  and `access_mode=disabled`.
- Authentication, membership, role checks, RLS and tenant isolation remain
  mandatory.
- No payment, subscription, receipt, renewal date or paid access is fabricated.
- Existing paid subscriptions, payments and entitlements are preserved.
- Checkout and renewal initiation return a customer-safe disabled response.
- Switching modes is reversible and does not delete historical records.

## Current verification status

The Early Access implementation is covered by backend regression tests and the
public package page has been inspected in the deployed application. The final
deployed Early Access UI verification is recorded in
`docs/early-access-ux-acceptance-results.md` after the deployment containing
the changes is available.
