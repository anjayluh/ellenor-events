# Screen and Interaction Inventory

This inventory is based on the actual Next.js routes under `frontend/app`, mounted FastAPI routers, and the rendered production browser checks performed on 2026-12-18.

## Public screens

| Route | Access | Inputs/actions | Backend/API | Output and states |
|---|---|---|---|---|
| `/` | Public or authenticated | Create account, Sign in; authenticated users use Dashboard/My Events | Auth state; authenticated dashboard loads accounts/projects/billing | Product landing for visitors; customer dashboard for event accounts; provider/admin role redirects |
| `/packages` | Public; checkout requires session | None for viewing; choose package for authenticated user | `GET /catalog/packages`; `POST /billing/checkout` or `/billing/subscription/renew` | Price, interval, benefits, limits; loading, error, pricing-to-be-confirmed, checkout status |
| `/login` | Public | Email, password, show-password, Create account, Forgot password | `POST /auth/login` | Session and redirect; invalid, unconfirmed, suspended, or generic recovery message |
| `/register` | Public | Display name, account type, email, password, confirmation, show-password | `POST /auth/register` | Confirmation card, existing-account guidance, or session in local/non-confirmation mode |
| `/forgot-password` | Public | Email | `POST /auth/password-reset/request` | Customer-safe accepted message; no account enumeration |
| `/reset-password` | Public with recovery token | New password, confirmation | `POST /auth/password-reset/confirm` | Password-updated message or expired/incomplete-link recovery |
| `/invite/[token]` | Public invite link | Name, email, Accept invite | `POST /invites/accept` | Accepted role/project output or invite error |
| `/guest-rsvp/[token]` | Public token link | Attending/not attending, attendee count, note | `GET/POST /guest-rsvps/{token}` | Invitation context, RSVP confirmation, invalid-token state |
| `/guest-invite/[token]` | Public token link | Same RSVP inputs as guest RSVP | Same public RSVP API | Alias of the public RSVP experience |

## Authenticated account screens

| Route | Access | Inputs/actions | Backend/API | Output and states |
|---|---|---|---|---|
| `/` authenticated | Authenticated event account | Open event, Create event, Review package | `GET /customer-accounts`, `/projects`, `/billing/subscription`; `POST /projects` | Account, subscription, entitlements, event cards, empty/no-package/no-event states |
| `/account` | Authenticated | Close account confirmation | `GET /billing/subscription`; `DELETE /auth/me` | Profile and subscription snapshot; private/sign-in state; closed-account redirect |
| `/billing` | Authenticated | Renew, view history, follow payment return | `GET /billing/subscription`, `/billing/checkout/status`; renewal via billing API | Subscription lifecycle, payment history, entitlements, pending/failed/success states |
| `/vendor-marketplace` | Public shell; meeting request requires project authorization | Select event, View work, Request meeting | `GET /vendors/marketplace`, portfolio; `POST /vendors/projects/{projectId}/bookings` | Provider profiles, portfolios, booking request result |

## Event workspace screens

All event tools use an active project from `?project={projectId}` unless otherwise noted. Project membership is required. Mutation routes additionally require the role/permission and current subscription write access.

| Route | Read roles | Mutation roles/permissions | Inputs/actions | Output |
|---|---|---|---|---|
| `/events/[projectId]` | Project members | Owner-level event editing | Event title/date edit; module links | Event overview, summaries, attention items and role-aware navigation |
| `/invites` | Project admins | Owner, partner, committee chair or explicit committee permission | Email, assigned role, budget visibility, permissions, resend/cancel | Team invitation and member-management state |
| `/guests` | Guest managers | Owner, partner, committee chair or `guest_invites.manage` | Guest CRUD, filters, invitation send/resend | Guest list, invitation/RSVP statuses, quota and summary |
| `/guest-invites` | Same as Guests | Same as Guests | Same guest/invitation actions | Alias of Guests |
| `/vendors` | Project members | Owner, partner, committee chair or `vendors.manage` | Vendor CRUD, search/category/status/outstanding filters, budget links | Vendor details, linked budget items and financial summary |
| `/tasks` | Project members | Owner, partner, committee chair, committee member or `tasks.manage` | Task CRUD, status actions, filters, assignee | Task list, summary, due/overdue and completion state |
| `/committee` | Same task implementation | Same task implementation | Same task fields | Alias of Tasks |
| `/timeline` | Project members | Owner, partner, committee chair or timeline/task permission | Schedule CRUD, date navigation, filters, quick status actions | Ordered timeline, next/current item and conflict warnings |
| `/meetings` | Project members | Owner, partner, committee chair, committee member or `meetings.manage` | Meeting CRUD, participants, agenda, notes, decisions, follow-up tasks, filters | Meeting details, attendance, decisions and notifications |
| `/budget` | Based on budget visibility | Owner/partner for editing; other roles depend on visibility | Budget totals, categories, line items, contributions, proposals | Budget summary, balance, paid/committed/actual values and exports |
| `/communications` | Eligible project members | Owner, partner, committee chair or `communications.manage` | Update/note title/body/type/priority/audience; read, pin, archive | Visible communications, unread count, read state, history |
| `/documents` | Project members permitted by document policy | Owner, partner, committee chair or `documents.manage` | File upload, category, description, search/filter/archive | Private file list, secure preview/download, archive history |
| `/reports` | Project members permitted by report policy | Read-only report/export actions | PDF and CSV export controls | Planning summary and downloadable exports |

## Provider and staff screens

| Route | Access | Inputs/actions | Output |
|---|---|---|---|
| `/vendor-portal` | `SERVICE_PROVIDER` account | Profile, portfolio, booking status, calendar, payment records | Provider profile, portfolio, bookings, calendar file, received-payment records |
| `/admin` | Active platform staff plus relevant admin permission | Grant/revoke admin, suspend/restore users, inspect logs/customers/catalog/billing/tokens | Platform operations tables and confirmation messages |
| `/staff` | Active staff role | Dashboard/project navigation | Project health, risk alerts, analytics |

## Common UI states

- **Loading:** State blocks explain what is being prepared.
- **Empty:** Pages explain what can be added next instead of fabricating data.
- **Unauthorized:** Sign-in or team-access state with a recovery link.
- **Forbidden:** Customer-safe permission message.
- **Validation:** Inline field guidance and disabled submit buttons until required fields are valid.
- **Success:** Inline status message and refreshed persisted record.
- **Destructive actions:** Confirmation dialogs for account closure, deletion and archive operations.
- **Responsive:** Public and authenticated shells use a collapsible navigation; tables use scrollers or responsive cards where implemented.

## Inventory findings

- `/guest-invites` and `/committee` are aliases, not separate product implementations.
- `/guest-rsvp/[token]` and `/guest-invite/[token]` use the same public RSVP component.
- `/staff` is a real route but is not a normal customer navigation item.
- `/notifications` is an API capability without a dedicated top-level frontend page.
- The public marketplace is reachable without a customer session; requesting a meeting still requires a selected authorized event.
