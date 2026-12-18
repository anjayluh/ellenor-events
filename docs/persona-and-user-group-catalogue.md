# Ellenor Events Persona and User-Group Catalogue

This catalogue describes the roles and states implemented in the repository. It distinguishes account type, event membership role, platform staff role, and subscription/access state.

## Permission dimensions

- **Account type:** `EVENT_OWNER` or `SERVICE_PROVIDER`, selected during registration.
- **Event role:** `OWNER`, `PARTNER`, `COMMITTEE_CHAIR`, `COMMITTEE_MEMBER`, `FAMILY_VIEWER`, or `GUEST_VIEWER`.
- **Platform staff role:** `SUPER_ADMIN`, `PLATFORM_ADMIN`, `OPERATIONS_MANAGER`, `SUPPORT_AGENT`, or `STAFF_VIEWER`.
- **Subscription state:** incomplete, active, expiring soon, expired, past due, failed, or cancelled.
- **Entitlement state:** each package capability has its own quantity, usage, status, and expiry. Subscription status does not replace project membership authorization.

## Public and prospective users

### Public visitor

- **Purpose:** Understand Ellenor Events and compare packages.
- **Primary goals:** Learn what the product does, see prices and benefits, register or sign in.
- **Access:** Home, Packages, registration, sign-in, password recovery, and public invitation/RSVP links.
- **Restrictions:** No customer account, event, billing, or private planning data.
- **Success:** Reaches a clear registration or sign-in action.
- **Likely confusion:** Package checkout requires authentication; public visitors cannot select a package directly.

### Prospective event customer

- **Purpose:** Create an event-planning account.
- **Inputs:** Display name, event-owner account type, email, password, password confirmation.
- **Success:** Account is created and confirmation instructions are shown.
- **Failure cases:** Invalid fields, existing account, unconfirmed existing account, confirmation email failure.

### Prospective service provider

- **Purpose:** Create a provider account and later publish a service profile.
- **Inputs:** Display name, service-provider account type, email, password, confirmation password.
- **Success:** Account confirmation flow, then provider portal access.
- **Failure cases:** Same authentication failures as an event customer.

### Registered but unverified user

- **Purpose:** Complete email confirmation before sign-in.
- **Access:** Confirmation-state UI and resend confirmation action.
- **Restrictions:** Cannot use authenticated customer or provider features until confirmed.
- **Success:** Opens the confirmation link, returns to the correct frontend origin, and signs in.

### Registered customer without a subscription

- **Purpose:** Review packages and activate access.
- **Access:** Dashboard, customer account, Packages, Billing, and any existing data allowed by account state.
- **Restrictions:** Paid event writes and entitlement-gated creation are blocked until verified package access exists.
- **Success:** Starts checkout and receives paid access only after server-side provider verification.

## Customer-account users

### Event owner

- **Purpose:** Own and operate an event workspace.
- **Access:** Full event-management permissions for owned events, subject to subscription write access and finite entitlements.
- **Primary tasks:** Create events, manage members, guests, vendors, tasks, meetings, timeline, budget, communications, documents, reports, and billing.
- **Restrictions:** Cannot bypass package limits or server-side authorization.
- **Success:** A paid, authenticated owner can complete event planning without changing accounts.

### Account holder with active access

- **Purpose:** Use included event-planning capabilities.
- **Access:** Account, billing, event workspaces, and included modules.
- **Success:** Writes are accepted while the effective subscription lifecycle is active.

### Account holder with pending or incomplete payment

- **Purpose:** Finish checkout.
- **Access:** Billing status and recovery actions.
- **Restrictions:** Paid access is not activated from a browser return alone.
- **Success:** Provider verification changes the payment and subscription state.

### Account holder with expired, failed, or cancelled access

- **Purpose:** Review existing records and renew.
- **Access:** Existing event information remains available according to the read-only policy; Billing and Packages remain available.
- **Restrictions:** Paid writes return a structured payment-required/read-only response.
- **Success:** Renewal restores write access without deleting event data.

### Customer with multiple events

- **Purpose:** Select the correct event while using shared planning modules.
- **Access:** Only projects for which the user has membership.
- **Success:** The active-event selector and `?project=` context keep records scoped to the selected event.

### Customer with different roles across events

- **Purpose:** Manage one event while contributing to another.
- **Access:** The current project's role and permissions are evaluated independently on each request.
- **Success:** Owner permissions in one event do not leak into another event.

## Event membership users

### `OWNER`

Full project administration and planning access. Can manage members, event details, budget, guests, vendors, tasks, meetings, communications, documents, and reports, subject to entitlement and subscription state.

### `PARTNER`

The second owner-level planning role. Receives the owner/partner project permissions implemented by the backend and can manage the same major event areas.

### `COMMITTEE_CHAIR`

Can manage committee access and the default planning areas: guests/invitations, vendors, meetings, tasks, communications, and documents. Budget access depends on the project's configured budget visibility and does not automatically equal budget editing.

### `COMMITTEE_MEMBER`

Can view the event areas allowed by membership and, by default, manage meetings and tasks. Additional permissions can be explicitly granted. Budget and guest-management access are not automatically granted.

### `FAMILY_VIEWER`

Read-oriented event access. Can see the event overview, details, meetings, timeline, contribution-level budget view where configured, communications, documents, and reports. No default mutation rights.

### `GUEST_VIEWER`

Most restricted internal event role. Can view overview, event details, meetings, timeline, and reports. It is not an owner-management role and does not automatically expose budget, guest, vendor, task, team, or private communication controls.

## External event participants

### Public guest invitee without RSVP

- Opens a token URL without an Ellenor account.
- Sees only recipient name, event context, date, invitation card, and RSVP controls.
- Can submit attending/not attending, attendee count, and an optional note.

### Public guest invitee with RSVP

- Reopens the same token URL.
- Sees the current response and can update it where token policy permits.
- Cannot access the event workspace or other guest records.

### Invalid or unavailable invitee token

- Sees a friendly invitation-not-found state.
- Must ask the event host to resend the invitation.

## Service marketplace users

### Event customer browsing providers

Can browse active provider profiles and portfolio items. An event must be selected before requesting a provider meeting. The output is a booking/meeting request associated with the selected event.

### Service provider with a profile

Can manage business profile, portfolio, bookings, meeting information, calendar downloads, and payments received for their own bookings.

### Provider with an existing booking

Can view the event title/date and booking status, download a calendar file where scheduled, review payment records, and update the booking through provider-authorized endpoints.

## Internal platform users

### `SUPER_ADMIN`

Highest platform administration role. The admin surface treats this role as having full administrative access.

### `PLATFORM_ADMIN`

Can receive selected platform permissions such as users, projects, catalog, billing, logs, or staff management.

### `OPERATIONS_MANAGER`

Operational access configured through explicit admin permissions.

### `SUPPORT_AGENT`

Support access configured through explicit admin permissions. It must not be assumed to have full administrative access.

### `STAFF_VIEWER`

Read-oriented staff access for operational dashboards and permitted reports.

## Common failure scenarios

- No session: sign-in state or `401` response.
- Invalid session: refresh or sign-in recovery.
- Suspended account: customer-safe paused-account message.
- Removed member: project access denied.
- Expired subscription: read-only existing data plus renewal path.
- Exhausted entitlement: structured business error; no over-limit record is created.
- Cross-project ID: authorization or not-found response; no data disclosure.
- Provider not configured: checkout-safe error; no paid access is granted.
