# Ellenor Events Customer Journey Inventory

This inventory describes the customer-facing paths currently implemented in the
application. It is intentionally based on the mounted FastAPI routes and the
frontend pages, not on future product ideas.

## Registration and first access

| Stage | Frontend | Backend | Access and expected result |
| --- | --- | --- | --- |
| Discover | `/`, `/packages` | `GET /catalog/packages` | Public. The visitor sees the product and current public package catalogue. |
| Register | `/register` | `POST /auth/register` | Public. Supabase Auth creates the identity; the user is asked to confirm email when required. |
| Confirm | Provider email link | Supabase Auth redirect | The redirect must return to an allowed Ellenor Events origin and then `/login`. |
| Sign in | `/login` | `POST /auth/login` | Public. The backend returns an access/refresh session and the frontend persists it locally. |
| Restore | Any portal route | `POST /auth/refresh` when needed | The session lifecycle refreshes before expiry and coordinates refresh-token rotation across tabs. |
| Dashboard | `/` | `GET /customer-accounts`, `GET /projects`, `GET /billing/subscription` | Authenticated. The user sees their customer account, subscription and event workspaces. |
| Profile | `/account` | `DELETE /auth/me` currently; profile read is session-backed | Authenticated. The display name is the primary identity; email remains account detail. |

## Package discovery and checkout

1. `/packages` loads `GET /catalog/packages`.
2. The frontend displays backend-owned prices, currencies, intervals and
   entitlement grants. It sends only `package_price_id` to checkout.
3. `POST /billing/checkout` resolves the price and package server-side, creates
   an incomplete subscription and initiated payment transaction, and asks the
   configured provider for a checkout session.
4. The provider redirects to `/billing` with a provider/reference correlation.
5. The provider webhook reaches `/billing/webhooks/flutterwave` or
   `/billing/webhooks/morzepay`. The backend verifies the signature, retrieves
   the provider transaction, checks reference/amount/currency, then activates
   the subscription and its entitlements only for verified success.
6. `/billing` reads `GET /billing/subscription` and presents the resulting
   status, package, entitlements, payment history and recovery action.

The browser return is never payment proof. A pending return remains pending
until the verified webhook path updates the transaction.

## Active product usage

After activation, the customer uses the event workspace at
`/events/{projectId}`. The event routes are project-scoped and use the existing
membership and subscription write checks:

- Guests and invitations: `/guests`, `/guest-invites`, `/guest-rsvp/[token]`.
- Vendors: `/vendors`, `/vendor-marketplace`.
- Tasks and timeline: `/tasks`, `/timeline`.
- Budget: `/budget`.
- Communications: `/communications`.
- Documents, meetings and reports: `/documents`, `/meetings`, `/reports`.
- Members and invites: `/invites`, `/committee`.

Representative backend operations are mounted below
`/projects/{project_id}` and include guests, vendors, tasks, timeline, budget,
communications, documents, meetings, notifications, reports and members.
Project membership is checked on every protected project route; mutation routes
also apply the existing planning permission and subscription write checks.

## Subscription lifecycle

| State | Customer experience | Backend authority |
| --- | --- | --- |
| Incomplete/pending | Payment history shows the attempt; no paid access is granted. | Provider verification has not succeeded. |
| Active | Package and entitlement usage are visible; included event writes work. | `subscription_lifecycle_status` and entitlement activity. |
| Expiring soon | Renewal is available while existing access remains active. | Period-end comparison against the current UTC instant. |
| Expired | Account and existing event data remain available according to read-only policy; paid writes return a structured payment-required response. | `require_project_write_access`; daily maintenance only synchronizes stored status. |
| Failed/cancelled | No new paid entitlement is granted; renewal is offered where appropriate. | Verified payment status and subscription lifecycle. |

## Failure and recovery paths

- Unauthenticated protected-page access: show a sign-in action; the API returns
  `401` without weakening authorization.
- Expired access: preserve the account/data and link back to Packages/Billing;
  do not clear the auth session.
- Failed or cancelled payment: keep the transaction non-successful and offer a
  retry without creating duplicate pending records for the same package.
- Pending provider return: show that verification is still in progress and
  refresh the billing state; never show success from a URL parameter alone.
- Provider outage or incomplete configuration: show a customer-safe checkout
  message and keep secrets/server diagnostics out of the browser.

## Administrative and provider journeys

- `/admin` and `/staff` are separate protected team areas. Backend staff/admin
  permissions, not navigation visibility, are authoritative.
- `/vendor-portal` and the `/vendors/portal/*` APIs are for service-provider
  accounts. Marketplace browsing is separate from the customer event vendor
  directory.
- Public guest invite/RSVP routes are token-scoped and do not grant access to
  customer billing, projects or internal event data.
