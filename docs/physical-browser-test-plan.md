# Physical Browser Test Plan

## Objective

Prove that each reachable user group can complete its intended task in the actual browser, not only through unit tests or source inspection.

## Environments

- Production URL: `https://ellenor-events.vercel.app`
- Browser method: controlled in-app browser tab with DOM-visible interaction.
- No production payment was initiated.
- No existing customer mutation was performed.

## Test data policy

- Use dedicated QA identities only.
- Mask identifiers in reports.
- Do not print passwords, access tokens, refresh tokens, or provider secrets.
- For mutations, use isolated QA projects and remove temporary records when safe.
- If a required role, email confirmation, provider sandbox, or staff credential is unavailable, mark the journey blocked rather than claiming success.

## Test suites

### Public suite

1. Home loads and presents clear navigation.
2. Packages loads backend-provided prices and benefits.
3. Registration blocks invalid/incomplete input.
4. Login presents actionable recovery links.
5. Password reset presents email and token recovery states.
6. Unauthenticated billing/admin/staff/event routes show safe recovery states.
7. Invalid RSVP token shows a friendly not-found state.
8. Provider portal without a session shows sign-in guidance.

### Owner subscription suite

1. Register or sign in with a QA owner.
2. Confirm the customer account and event state.
3. Review packages and benefits.
4. Start sandbox checkout using a backend price ID.
5. Verify provider return and server-side verification.
6. Verify package, subscription, payments and entitlements.
7. Create event and use included modules.
8. Verify expiry/read-only and renewal using isolated test data.

### Event-role suite

For each role, verify positive and negative access:

- `OWNER`
- `PARTNER`
- `COMMITTEE_CHAIR`
- `COMMITTEE_MEMBER`
- `FAMILY_VIEWER`
- `GUEST_VIEWER`

Check overview, members, guests, vendors, tasks, meetings, timeline, budget, communications, documents and reports.

### Guest/RSVP suite

1. Create a guest with a QA email.
2. Send invitation through the safe configured provider.
3. Open the token unauthenticated.
4. Submit attending and not-attending responses.
5. Confirm status/count changes in the authenticated Guests page and event dashboard.
6. Attempt invalid and cross-token access.

### Provider suite

1. Register/sign in as a provider.
2. Complete profile and portfolio.
3. Browse marketplace as customer.
4. Request meeting against a QA event.
5. Confirm booking in provider portal.
6. Download calendar file.
7. Record a received payment.
8. Attempt access to another provider's records.

### Admin/staff suite

1. Sign in with authorized staff account.
2. Verify permitted admin sections.
3. Grant/revoke staff access only with permission.
4. Suspend/restore a dedicated QA user.
5. Inspect audit logs and operational health.
6. Verify ordinary users receive a safe access-denied state.

## Evidence fields

For every journey record:

- Persona and masked account identifier.
- Environment and deployment commit.
- Route and viewport.
- Action and input summary.
- Expected result.
- Actual result.
- Pass, fail, partial, blocked, or automated-only.
- Severity and request ID when relevant.
- Screenshot or DOM/browser evidence.
- Root cause and fix.
- Retest result.

## Responsive checks

Use desktop and mobile viewports and verify:

- Navigation opens and closes.
- Forms remain usable.
- Buttons wrap without clipping.
- Tables scroll or reflow intentionally.
- Errors and success messages remain visible.
- Focus and labels remain accessible.

## Safety gates

- Do not use real-money payment.
- Do not alter real customer subscriptions.
- Do not delete real customer data.
- Do not upload private customer documents.
- Do not accept or send external invitations without a dedicated QA identity.
