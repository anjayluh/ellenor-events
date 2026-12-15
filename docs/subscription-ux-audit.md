# Subscription and Payment UX Audit

## Findings

| Severity | Journey | Finding | Correction status |
| --- | --- | --- | --- |
| High | Provider return | `/billing?provider=...&reference=...` can be shown without a session and the page has no returned-payment state. A browser return alone must not activate access, but the customer needs a clear pending/success/failure explanation. | In progress: add authenticated, account-scoped checkout-status lookup and billing-page reconciliation. |
| High | Checkout context | Checkout sessions used the configured canonical redirect URL even when checkout started from a different allowed frontend origin. | In progress: derive the callback from the validated frontend-origin header, with a configured fallback. |
| High | Production readiness | Production is intentionally configured for Flutterwave, but the required secret and webhook secret are not present. A real production payment cannot be claimed until the owner configures them. | External configuration required; no provider switch made. |
| Medium | Post-purchase onboarding | Billing shows the subscription but does not clearly direct a first-time customer to create the first event. | Planned in the next UI commit after the return state. |
| Medium | Profile visibility | Account uses the display name correctly, but subscription/payment summary is not surfaced in the account screen. | Planned in the next UI commit. |
| Medium | Package messaging | Package cards are live-data driven, but a customer can encounter a package capability mismatch if the catalog grants are not aligned. | Documented; requires product/catalog decision before changing the database. |
| Low | Recovery | Existing pending checkout reuse prevents duplicate package checkout records, but the UI needs an explicit resume/payment-pending state. | Planned with the return-state UI. |

## Non-negotiable safety rules

- Never activate a subscription from a provider redirect query alone.
- Never expose Morzepay, Flutterwave, Supabase service-role or webhook secrets
  to the browser.
- Never clear the auth session merely because payment is pending, failed or
  cancelled.
- Keep paid subscription verification and entitlement activation on the
  server-side webhook/verification path.
