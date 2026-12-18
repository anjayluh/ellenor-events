# Failed Journey and Defect Register

## Severity definitions

- **P0:** Security, payment integrity, data loss, or account-access failure.
- **P1:** A primary customer journey cannot be completed.
- **P2:** Important functionality or usability is significantly impaired.
- **P3:** Minor visual, content, or convenience issue.

## Findings from this audit

### EE-AUDIT-001 — Provider-backed payment journey not browser-verifiable

- **Severity:** Blocked external dependency, not confirmed application defect.
- **Persona:** Prospective/event-owner customer.
- **Journey:** Packages → checkout → provider → billing return → active access.
- **Observed state:** Public package browsing works, but no authorized sandbox payment was available for this audit.
- **Root cause:** Production is configured for Flutterwave, while server-side Flutterwave credentials/webhook setup are not available to the test.
- **Action:** No code change. Do not substitute a fake payment or mark a transaction successful.
- **Next step:** Configure Flutterwave test credentials and webhook secret, or provide an authorized sandbox account. Repeat the full journey with isolated QA data.

### EE-AUDIT-002 — Role-positive journeys lack authorized test identities

- **Severity:** Blocked test prerequisite.
- **Persona:** Partner, committee chair, committee member, family viewer, guest viewer, provider, staff/admin.
- **Observed state:** Anonymous boundaries were tested; positive role journeys were not claimed.
- **Root cause:** No authorized credentials/test accounts for all distinct roles were available in the browser.
- **Action:** No code change and no production account mutation.
- **Next step:** Supply or create isolated Preview/QA identities for each role and a safe test project.

### EE-AUDIT-003 — Register screen retains a login-oriented footer message

- **Severity:** P3 content consistency issue.
- **Screen:** `/register`.
- **Observed state:** The registration form correctly presents registration guidance, but the live footer message reads “Sign in to continue to your Ellenor Events workspace.”
- **Expected:** Registration-specific guidance such as “Create your account in a few simple steps.”
- **Action:** Updated `frontend/components/LoginForm.tsx` to initialize registration and reset-mode guidance correctly.
- **Retest:** PASS in production deployment `ad16db8`; `/register` now shows “Create your account in a few simple steps.”

## Previously corrected issues confirmed by repository state

- Effective subscription lifecycle is used in customer-facing status and renewal paths rather than stale stored status alone.
- Package benefit wording uses `1 account owner` rather than `1 account owners`.
- Protected screens use customer-safe sign-in/permission messages.
- Invalid RSVP tokens use a friendly not-found state.

## No P0 or P1 defect confirmed in reachable public testing

The public and unauthenticated checks did not reveal a confirmed security, payment-integrity, or primary-access defect. Authenticated role journeys remain unverified rather than passed.

## Required retest register

Before declaring the product fully journey-complete, retest EE-AUDIT-001 and EE-AUDIT-002 with authorized QA accounts and a provider sandbox. The result must include persisted records, role restrictions, payment verification, renewal, and expiry evidence.
