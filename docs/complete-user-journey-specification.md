# Complete User-Journey Specification

This document records the implemented journeys, their screens, inputs, validation, operations, outputs, permissions, transitions, and recovery paths.

## Journey 1: Public discovery and registration

| Step | Persona/state | Screen | Inputs and validation | System operation | Output and next step | Failure/recovery |
|---|---|---|---|---|---|---|
| 1 | Public visitor | `/` Home | None; activate Home, Packages, Create account, or Sign in | Render public shell | Product explanation and clear CTAs | Reload or use top navigation |
| 2 | Public visitor | `/packages` | None | `GET /catalog/packages` | Backend prices, intervals, benefits, limits, and checkout availability | Loading, catalog error, or “pricing to be confirmed” state |
| 3 | Prospective customer/provider | `/register` | Display name >= 2 characters; account type; valid email; password >= 8 characters; matching confirmation | `POST /auth/register` | Confirmation-needed card or authenticated token in a non-confirmation environment | Existing-account guidance, invalid form, email-service error, retry/resend |
| 4 | Registered unverified user | Provider confirmation link | Link token; destination is derived from request origin/allowed frontend origin | Supabase Auth confirms identity | Return to the correct Ellenor Events frontend and sign-in path | Request another confirmation email; check inbox/spam; support if delivery is unavailable |
| 5 | Confirmed user | `/login` | Email and password; password can be shown with the visibility control | `POST /auth/login`; save access/refresh session | Redirect to `/` for event accounts or `/vendor-portal` for providers | Invalid credentials, unconfirmed account, suspended account, retry or reset password |

## Journey 2: Password recovery

| Step | Screen | Inputs/validation | Operation | Output/recovery |
|---|---|---|---|---|
| 1 | `/forgot-password` | Valid email format | `POST /auth/password-reset/request` | Customer-safe accepted message; check inbox/spam; retry if nothing arrives |
| 2 | Email link | Secure recovery token | Supabase Auth recovery redirect | `/reset-password` with token |
| 3 | `/reset-password` | Token present; new password >= 8; matching confirmation | `POST /auth/password-reset/confirm` | Password updated; return to sign in | Missing/expired token message and new reset request path |

## Journey 3: New customer activation

| Step | Starting state | Screen | Inputs | Operation/output | Permission/entitlement |
|---|---|---|---|---|---|
| 1 | Confirmed, signed in, no paid package | `/` Dashboard | None | Customer accounts, projects, and billing load | Authenticated account |
| 2 | Same | `/packages` | Choose one backend-provided price | `POST /billing/checkout` with only `package_price_id` | Provider checkout URL; amount/currency come from server catalog |
| 3 | Payment pending | Provider checkout | Provider's own payment inputs | Provider handles payment; webhook remains authoritative | No paid access yet |
| 4 | Return from provider | `/billing?provider=...&reference=...` | None | `GET /billing/subscription`, `GET /billing/checkout/status` | Pending, failed, cancelled, or verified-success state | Refresh while verification is pending; retry from Packages if failed |
| 5 | Verified success | `/billing` then `/` | None | Subscription and entitlements are visible | Active subscription grants included access |
| 6 | Active customer | Create-event form on `/` | Event type, title >= 4 characters, optional non-past date | `POST /projects` and owner membership creation | Event card and `/events/{projectId}` | Entitlement-required response if no event capacity |

## Journey 4: Account and subscription management

| Step | Screen | Inputs | Output |
|---|---|---|---|
| 1 | `/account` | None | Display name, email, account type/status, current package and renewal/expiry date |
| 2 | `/billing` | None | Lifecycle-aware subscription status, package, price, interval, start, expiry/renewal, entitlements, history, payments |
| 3 | `/packages` | Package price | New checkout or renewal checkout; expired access uses `/billing/subscription/renew` |
| 4 | Expired subscription | `/billing`, existing event | No destructive data change; read-only guidance and Renew subscription action |
| 5 | Close account | `/account` and confirmation dialog | Explicit close-account confirmation | `DELETE /auth/me`, session cleared, event history retained according to account policy |

## Journey 5: Event workspace

| Step | Screen | Inputs | Output |
|---|---|---|---|
| 1 | `/events/{projectId}` | Project ID from event card | Project membership, role, dashboard summaries, attention items and navigation |
| 2 | Event details section | Title >= 4, optional date | `PATCH /projects/{projectId}`; updated title/date remains visible |
| 3 | Team Access `/invites?project=...` | Email, role, budget visibility, optional permissions | Invite record/link, delivery status, member role after acceptance |
| 4 | Guests `/guests?project=...` | Guest identity/contact/category/group/notes; invitation action | Guest record, entitlement usage, invitation status, RSVP summaries |
| 5 | Vendors `/vendors?project=...` | Name, category, contact/status; search and filters | Vendor record, status, linked budget totals, outstanding balance |
| 6 | Tasks `/tasks?project=...` | Title, description, status, priority, category, assignee, due date; filters | Task record, status transitions, due/overdue summaries |
| 7 | Timeline `/timeline?project=...` | Title, category, start/end, location, assignee, status, notes; date/filter controls | Ordered schedule, current/next item, conflict warning |
| 8 | Meetings `/meetings?project=...` | Title, category, start/end, location/link, description, agenda, participants, notes, decisions, follow-up task | Meeting, attendance, decisions, notes and notification records |
| 9 | Budget `/budget?project=...` | Totals, categories, line items, planned/committed/actual/paid values, contributions, vendor link | Budget summary, balance, variance and contribution output |
| 10 | Communications `/communications?project=...` | Title, body, type, priority, audience, selected recipients; read/pin/archive actions | Published event update/note, unread state, pinned/archive history |
| 11 | Documents `/documents?project=...` | File <= 10 MB and supported type, category, description; filters | Private file record, secure open/download, edit description, archive |
| 12 | Reports `/reports?project=...` | PDF or CSV export action | Read-only report summary and downloadable export |

## Journey 6: Guest invitation and RSVP

| Step | Screen | Inputs | Operation/output |
|---|---|---|---|
| 1 | Owner/member Guests page | Guest fields and email | Guest created only when guest entitlement permits |
| 2 | Send invitation | Send or resend action | Backend loads event/guest data, checks invitation-email entitlement, creates invitation and sends through configured provider |
| 3 | `/guest-rsvp/{token}` or `/guest-invite/{token}` | Token only to open; attendee count and optional note to respond | Public guest details and invitation card; no login required |
| 4 | RSVP action | Attending or Not attending | RSVP status, count, note, response timestamp saved against the token's guest only |
| 5 | Return to Guests/dashboard | None | Guest status and summary counts update |

Invalid tokens show a friendly not-found state and do not expose project data.

## Journey 7: Provider onboarding and booking

| Step | Screen | Inputs | Output |
|---|---|---|---|
| 1 | `/vendor-portal` unauthenticated | None | Sign-in requirement |
| 2 | Provider profile | Business name, category, contact email/phone, location, bio, payment details | Saved provider profile |
| 3 | Portfolio | Title, public image URL, caption | Portfolio item added/deleted |
| 4 | Customer marketplace | Event selection, View work, Request meeting | Provider profiles/portfolio; booking request tied to selected event |
| 5 | Provider bookings | Booking status actions | Booking status and event details updated |
| 6 | Calendar | Add to calendar | `.ics` file downloaded |
| 7 | Provider payment record | Booking, amount, received date, method, reference, notes | Payment received record attached to provider booking |

## Journey 8: Staff and admin operations

| Screen | Inputs | Output | Required state |
|---|---|---|---|
| `/admin` | Admin email, staff role, permission checkboxes; suspend/restore and revoke actions | Staff access, user status, audit logs, customer accounts, catalog, billing, token records | Authenticated staff member with the relevant admin permission |
| `/staff` | Dashboard/project navigation; no ordinary mutation form | Active/archived projects, health, risks, tasks, meetings, vendors, budget variance, analytics | Active staff member in an allowed staff role |

## Shared failure and recovery rules

- `401`: show sign-in recovery and do not reveal private data.
- `403`: explain lack of event/team permission; do not suggest that hiding a button is the security control.
- `402`: explain missing/expired entitlement or read-only subscription and link to Packages/Billing.
- `404`: show a resource-not-found or invitation-not-found state without cross-tenant details.
- `422`: highlight validation problem in customer language.
- `5xx`: show a retry-safe message without SQL, stack traces, or provider secrets.
