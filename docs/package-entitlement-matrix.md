# Ellenor Events Package Entitlement Matrix

This matrix is derived from the package grants seeded by migrations
`202609220002_package_catalog_entitlement_mapping.sql` and
`202609220003_billing_checkout_subscriptions.sql`. Prices are backend-owned.
The frontend displays the grants returned by `GET /catalog/packages`; it does
not define limits.

## Public packages

| Package | Price | Duration | Included grants | Current UI/backend evidence |
| --- | --- | --- | --- | --- |
| Starter Event | UGX 30,000 | Monthly | 1 event; 1 owner; 10 collaborators/event; 20 committee members/event; 20 vendors/event; 300 guests/event; 500 invitation emails/month; event management; committee management; invitations; introduction family structure; documents and notes; payment/deposit tracking; budget, RSVP, meetings and tasks from the earlier catalog grant set | `/packages` renders the live grants. Event creation, guests, invitations, budget, meetings and tasks use project/account authorization and entitlement helpers. Vendor management also requires the vendor capability grant; the existing phase-3 seed does not add that boolean grant to Starter, so this is a product/catalog mismatch to resolve before advertising vendors as included. |
| Family Coordination | UGX 50,000 | Monthly | 1 event; 2 owners; 25 collaborators/event; 50 committee members/event; 40 vendors/event; 500 guests/event; 1,000 invitation emails/month; event management; committee management; invitations; introduction family structure; documents and notes; payment/deposit tracking; budget; RSVP; vendor management; meetings; tasks | `/packages` renders the live grants. The backend has project-scoped APIs and focused entitlement/permission checks for these modules. |

## Authority and verification rules

- `package_prices` is authoritative for amount, currency and billing interval.
- `package_entitlement_grants` is authoritative for included capabilities and
  finite quantities.
- `account_entitlements` is authoritative after a verified payment or valid
  marketing redemption. Paid grants take precedence over marketing and legacy
  compatibility access.
- The frontend cannot submit an amount, currency, package code or allowance.
- The backend must check an entitlement or the existing role/permission before
  allowing a protected action. Hiding a button is not access control.
- `events`, guest/vendor/collaborator quantities and invitation-email usage are
  usage-tracked. Boolean grants represent capability access rather than a
  numeric allowance.

## Current gap register

1. The package catalogue contains the intended limits, but the Starter grant
   set and the later phase-3 grant set are not perfectly aligned for every
   boolean feature. This should be resolved by a reviewed catalog/migration
   change, not by hard-coding a frontend exception.
2. The current payment return page reads the billing overview but does not yet
   reconcile a returned provider reference or explain verification progress.
3. Account currently shows profile/session details and account closure, but
   subscription and payment history are easier to find from Billing than from
   the profile page. The subscription summary should be surfaced in Account as
   a direct link/summary.

## Test evidence

- Backend billing and provider tests verify server-owned amount/currency,
  idempotent pending checkout reuse, signature verification, provider-side
  verification, amount/currency matching, activation, failed/pending behavior,
  and duplicate webhook handling.
- Browser QA has confirmed the Morzepay sandbox configuration is recognized in
  the QA Preview deployment. A real sandbox payment has not been claimed here;
  the existing E2E account was not used to create another payment without an
  explicit approval because it already has billing/event data.
