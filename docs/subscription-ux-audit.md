# Subscription and Payment UX Audit

## Findings

| Severity | Journey | Finding | Correction status |
| --- | --- | --- | --- |
| High | Provider return | `/billing?provider=...&reference=...` can be shown without a session and the page has no returned-payment state. A browser return alone must not activate access, but the customer needs a clear pending/success/failure explanation. | Corrected: the signed-in account now performs an account-scoped checkout-status lookup and the billing page presents pending, failed, or verified states without granting access from the URL. |
| High | Checkout context | Checkout sessions used the configured canonical redirect URL even when checkout started from a different allowed frontend origin. | Corrected: the backend derives the callback from the validated frontend-origin header and uses the configured URL only as a safe fallback. |
| High | Production readiness | Production is intentionally configured for Flutterwave, but the required secret and webhook secret are not present. A real production payment cannot be claimed until the owner configures them. | External configuration required; no provider switch made. |
| Medium | Post-purchase onboarding | Billing shows the subscription but does not clearly direct a first-time customer to create the first event. | Corrected: an active customer with no events receives a first-event action on the dashboard. |
| Medium | Profile visibility | Account uses the display name correctly, but subscription/payment summary is not surfaced in the account screen. | Corrected: Account now shows the current package, lifecycle status, amount, interval, and renewal/expiry date with a Billing link. |
| Medium | Package messaging | Package cards are live-data driven, but a customer can encounter a package capability mismatch if the catalog grants are not aligned. | Documented; requires product/catalog decision before changing the database. |
| Low | Recovery | Existing pending checkout reuse prevents duplicate package checkout records, but the UI needs an explicit resume/payment-pending state. | Corrected: the return page polls the account-scoped status and gives the customer a safe refresh/recovery message. |

## Lifecycle correction

The backend evaluates write access against the current UTC instant on every
project-scoped mutation. The daily maintenance endpoint synchronizes stored
subscription/entitlement status and creates deduplicated reminder records; it
is not the access-control mechanism. The customer-facing Account, Dashboard,
Billing and Packages surfaces now use the backend `lifecycle_status` as well,
so an `ACTIVE` row whose period has elapsed is shown as expired and offered a
renewal path rather than being presented as active.

## Non-negotiable safety rules

- Never activate a subscription from a provider redirect query alone.
- Never expose Morzepay, Flutterwave, Supabase service-role or webhook secrets
  to the browser.
- Never clear the auth session merely because payment is pending, failed or
  cancelled.
- Keep paid subscription verification and entitlement activation on the
  server-side webhook/verification path.
