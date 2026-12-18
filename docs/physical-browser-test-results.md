# Physical Browser Test Results

Test date: 2026-12-18

Environment: `https://ellenor-events.vercel.app`

Method: Actual browser navigation and rendered-page inspection. These results are not inferred from unit tests.

## Completed browser checks

| Persona | Route/action | Expected | Actual | Result |
|---|---|---|---|---|
| Public visitor | `/` | Product explanation and clear entry navigation | Home, Packages, Create account and Sign in were visible; hero and product principles rendered | PASS |
| Public visitor | `/packages` | Backend package catalogue with benefits and prices | Starter Event and Family Coordination showed prices, intervals, limits and benefits; future items clearly said pricing to be confirmed | PASS |
| Prospective customer | `/register` | Registration form with required controls | Display name, account type, email, password, confirmation and show-password controls rendered; Create account was disabled until valid input | PASS |
| Public visitor | `/login` | Clear sign-in and recovery actions | Email/password form, password visibility, Create account and Forgot password rendered | PASS |
| Public visitor | `/forgot-password` | Clear reset form | Email input, secure-reset explanation, submit action and sign-in return rendered | PASS |
| Anonymous visitor | `/billing` | Safe sign-in recovery, no private data | “Billing unavailable”, “Please sign in to continue”, and Sign in action rendered | PASS |
| Anonymous visitor | `/admin` | Team-area boundary | Sign-in-required state rendered with Go to sign in | PASS |
| Anonymous visitor | `/staff` | Staff boundary | Team sign-in-required state rendered | PASS |
| Anonymous visitor | `/events/{invalid-id}` | Private route boundary | Sign-in-required state rendered | PASS |
| Anonymous visitor | `/vendor-portal` | Provider sign-in boundary | Sign-in-to-manage-provider-profile state rendered | PASS |
| Public visitor | `/vendor-marketplace` | Public provider browsing or empty state | Marketplace heading rendered; no active vendors state rendered; no private customer data exposed | PASS |
| Public guest | `/guest-rsvp/not-a-real-token` | Friendly invalid-token response | Invitation-not-found message asked host to resend; no event data exposed | PASS |
| Prospective customer | `/register` after deployment `ad16db8` | Registration-specific guidance | Footer now reads “Create your account in a few simple steps.” | PASS |
| Public visitor | `/health` | Production runtime health | `status: ok`, `service: eecs-api` | PASS |

## Partial or blocked browser journeys

| Journey | Status | Reason |
|---|---|---|
| Event-owner authenticated dashboard | BLOCKED | No authorized QA credentials/session were available in the browser for this audit turn |
| Authenticated package checkout | BLOCKED | Production provider is Flutterwave and server-only provider credentials are not configured; no real-money transaction was attempted |
| Payment verification and entitlement activation | BLOCKED | Requires a configured sandbox/provider account and controlled webhook/payment result |
| Renewal before/after expiry | BLOCKED | Requires isolated subscription test data and a safe provider result; production records were not mutated |
| Partner/committee/family/guest role journeys | BLOCKED | No authorized accounts for each role were supplied |
| Provider profile and booking journey | BLOCKED | No authorized provider QA account was supplied |
| Admin/staff positive journey | BLOCKED | No authorized staff credentials were supplied |
| Email delivery journey | NOT PERFORMED | No email account was used or altered during this audit |

## Browser versus automated evidence

- The PASS results above are physical browser results.
- Backend authorization, subscription lifecycle, entitlement and API behaviour remain supported by the automated suite, but those tests are not counted as browser passes.
- No authenticated or payment journey is reported as passed solely because an API or build test exists.

## Browser evidence notes

- The package page visibly showed `USh 30,000 / monthly` for Starter Event and `USh 50,000 / monthly` for Family Coordination.
- The package page visibly showed the corrected singular wording `1 account owner`.
- The invalid RSVP page visibly showed a customer-safe not-found message.
- Protected screens visibly provided navigation to sign in rather than showing raw bearer-token or database errors.
