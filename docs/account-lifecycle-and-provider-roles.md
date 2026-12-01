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

Closing an account is a server-side workflow. In Supabase mode it first marks the user `DELETION_PENDING`, then removes the Auth identity through the server-only admin API, and only then anonymizes the application user while preserving event, financial, and audit history. If the Auth call fails, the account remains blocked in `DELETION_PENDING`; an authorized administrator can retry the closure through the protected admin deletion-retry endpoint. A missing Auth identity is treated as already deleted. Provider profiles are suspended rather than deleted.

The old email-based super-admin trigger has been removed. Existing staff rows are preserved, but changing an email address cannot create administrator access. Any initial super-admin bootstrap must be an explicit, one-time operation performed by a privileged server/database operator using the intended Auth user UUID; it is not exposed through public signup or ordinary admin self-service.

Direct browser roles cannot read the private `vendor_profiles` table, which contains provider payment details. Public provider discovery uses the `vendor_profiles_public` projection. Authenticated provider profile operations and authorized administrator operations remain server-side and can access private fields where permitted. Provider self-service updates preserve administrative profile status; status changes are managed through the protected `admin.vendors.manage` endpoint.

The account-type migration deliberately does not classify existing users from `vendor_profiles`. Legacy profile rows do not reliably prove that a user is a platform service provider. Before any manual classification, run this read-only preflight against a controlled database:

```sql
select count(*) as total_users from public.users;
select count(*) as total_vendor_profiles from public.vendor_profiles;
select count(distinct user_id) as users_with_vendor_profiles from public.vendor_profiles;
select u.id, u.email, u.account_type, u.status, sm.role as staff_role
from public.users u
left join public.staff_members sm on sm.user_id = u.id
where exists (select 1 from public.vendor_profiles vp where vp.user_id = u.id)
order by u.email;
select u.id, u.email, u.account_type, sm.role as staff_role
from public.users u
left join public.staff_members sm on sm.user_id = u.id
where exists (select 1 from public.vendor_profiles vp where vp.user_id = u.id)
  and u.account_type <> 'SERVICE_PROVIDER'
  and sm.user_id is null;
```

The last query reports possible classifications, not automatic changes. Each result requires an explicit business decision before changing `account_type`.

## Provider boundary

Provider profiles and portfolios remain distinct from event-scoped vendor records. Provider registration marks the application user as `SERVICE_PROVIDER`; provider portal routes require that type, while project creation requires `EVENT_OWNER`. Existing event bookings can still associate an event vendor record with a provider profile without granting the provider access to the event workspace.

## Migration/deployment order

Apply `supabase/migrations/202611020001_account_lifecycle_and_provider_roles.sql`, followed by `supabase/migrations/202611030001_security_corrections.sql`, before deploying the backend/frontend changes that read the new user fields. The first migration is additive and deliberately leaves ambiguous legacy provider profiles unchanged. The second is a forward correction for already-applied history: it removes the email-based admin trigger, replaces lifecycle and membership helpers, protects private provider columns, and hardens staff/provider policies without deleting event or billing data. Do not apply either migration to a remote project until the intended Supabase project is explicitly confirmed.
