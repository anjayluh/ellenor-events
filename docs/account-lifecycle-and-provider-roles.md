# Account Lifecycle and Provider Roles

## Account types

Public registration offers only two account types:

- `EVENT_OWNER` — plans and manages event workspaces.
- `SERVICE_PROVIDER` — maintains a provider profile and responds to event opportunities.

Platform administration is not a public registration option. Administrator access remains assigned through `staff_members`, with `SUPER_ADMIN` and delegated staff permissions enforced by the backend.

## Authentication behavior

Login keeps credential errors deliberately generic so the endpoint cannot be used to enumerate accounts. Registration explains duplicate addresses, and unconfirmed users can request another confirmation email through the environment-aware redirect flow. Resend requests are rate-limited using `auth_challenges`.

Confirmation and password-reset redirects use the request origin only when it is in `AUTH_ALLOWED_REDIRECT_ORIGINS`; otherwise the configured frontend fallback is used. Local development can therefore return to localhost while production returns to the deployed Ellenor Events login page.

## Account status

Application users can be `ACTIVE`, `SUSPENDED`, `DELETED`, or `DELETION_PENDING`. Suspended and deleted users are rejected by the authenticated dependency before project or provider data is served. Administrators can suspend or restore active accounts through the protected user-management API, but users cannot change their own account type or status through the database API.

Closing an account is a server-side workflow. In Supabase mode it first removes the Auth identity through the server-only admin API, then anonymizes the application user while preserving event, financial, and audit history. Provider profiles are suspended rather than deleted.

## Provider boundary

Provider profiles and portfolios remain distinct from event-scoped vendor records. Provider registration marks the application user as `SERVICE_PROVIDER`; provider portal routes require that type, while project creation requires `EVENT_OWNER`. Existing event bookings can still associate an event vendor record with a provider profile without granting the provider access to the event workspace.

## Migration/deployment order

Apply `supabase/migrations/202611020001_account_lifecycle_and_provider_roles.sql` before deploying the backend/frontend changes that read the new user fields. The migration is additive and updates active-user/RLS helper behavior without deleting event or billing data. Do not apply it to a remote project until the intended Supabase project is explicitly confirmed.
