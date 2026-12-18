# Senior UX Audit and Improvement Plan

## Overall assessment

The public experience has a clear, restrained Ellenor Events direction: calm copy, public navigation, package comparison, visible account-type choice, password confirmation, and customer-safe recovery states. The main product risk is not the public shell; it is the absence of repeatable authenticated role and payment evidence for a full production-readiness claim.

## Information architecture

### Strengths

- Public users can reach Home, Packages, Create account, and Sign in directly.
- Authenticated navigation distinguishes Dashboard, My Events, Packages, Billing, Account, and provider/admin areas.
- Event modules are project-scoped and share the active-event context.
- `/guest-invites` and `/committee` are recognizable aliases rather than competing implementations.

### Improvements

1. Add a visible, reusable active-event label to every event module so users always know which event they are editing.
2. Keep provider marketplace and event vendor directory terminology distinct in customer-facing copy.
3. Consider a dedicated notifications view if notification volume becomes material; the backend capability currently has no top-level screen.

## Interaction design

### Strengths

- Submit controls are disabled until required form values are valid.
- Destructive account, delete, and archive actions use confirmation steps.
- Billing return states distinguish verified, pending, failed and cancelled results.
- Expired access offers renewal instead of deleting event data.

### Improvements

1. Standardize success/error feedback across all modules using one visible status pattern.
2. Ensure role-restricted forms never display a mutation control that the backend will reject; where a control is retained for discoverability, explain the permission requirement before submission.
3. Add a consistent unsaved-change warning only where forms are long enough for accidental navigation to be costly.

## Content design

### Strengths

- Package benefits use customer-facing labels instead of entitlement keys.
- Protected pages avoid exposing raw “Bearer token” errors in normal UI states.
- RSVP and payment states explain the next action.

### Improvements

- Replace the registration footer's login-oriented message with registration-specific copy.
- Keep “renewal” and “expiry” language consistent across Dashboard, Account, Billing and Packages.
- Keep platform-only terms such as staff permissions and entitlement keys out of customer screens.

## Responsive and accessibility review plan

The physical audit must be repeated at desktop and mobile widths once authenticated identities are available. Required checks:

- Menu opens/closes with keyboard and has an accurate expanded state.
- Every input has a visible label and validation message.
- Focus remains visible after form errors and modal/dialog actions.
- Tables remain readable without forcing the user to guess hidden columns.
- Icon-only controls have accessible names.
- Status messages use `aria-live` where the current components support it.
- Error messages identify the field or action that needs correction.

## Subscription experience

The current architecture correctly separates browser return from provider verification. The remaining experience gap is evidence, not a safe shortcut: a real sandbox provider configuration is needed before the full payment/renewal journey can be declared passed.

## Prioritized improvement plan

| Priority | Improvement | Reason |
|---|---|---|
| P1 prerequisite | Establish isolated QA identities for every project role and a provider/admin role | Enables the required physical security and permission tests |
| P1 prerequisite | Configure an approved payment sandbox and webhook credentials | Enables real checkout, verification, activation and renewal testing |
| P2 | Standardize active-event context across all module headers | Reduces wrong-event editing risk for multi-event users |
| P2 | Align mutation affordances with backend permission outcomes | Avoids confusing rejected submissions |
| P3 | Correct registration footer copy | Improves first-time account-creation clarity |
| P3 | Add richer per-screen accessibility regression coverage | Protects keyboard, screen-reader and responsive quality |

## Release recommendation

Public discovery and unauthenticated boundaries are suitable for continued testing. Do not declare the complete multi-role/payment release verified until the blocked journeys are run with authorized isolated accounts and a safe provider sandbox.
