# Early Access Navigation Loading Fix

## Root cause

Authenticated navigation treated an unresolved billing lookup as enabled. While
the session and `/billing/subscription` request were still loading, Packages
and Billing rendered and were then removed when the account was identified as
Early Access.

## Fix

`frontend/components/AuthNav.tsx` now renders those links only when the backend
explicitly returns `billing_enabled: true`. A failed or unresolved lookup is
fail-closed and renders neither link. The existing role-specific navigation is
unchanged.

The frontend smoke assertion now protects this contract by requiring the
explicit `billingEnabled === true` condition.

## Verification boundary

Local lint, TypeScript checking, production build and smoke checks passed for
the change. The fix was committed as `8154428` and pushed to `origin/main`.

Physical production verification is still outstanding because this workspace
does not have Vercel credentials and no authenticated browser tab is available.
The live deployment must be checked after Vercel deploys the commit.
