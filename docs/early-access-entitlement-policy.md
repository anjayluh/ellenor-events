# Early Access Entitlement Policy

Early Access uses the existing `account_entitlements` table and entitlement
resolution service. It does not create a second quota or subscription model.

## Grant shape

- Key: `early_access`
- Quantity: unlimited (`NULL`)
- Source metadata: `EARLY_ACCESS`
- Access metadata: `access_mode=disabled`, `reason=early_access_mode`
- Scope: the customer's account, resolved through the existing account/project
  membership architecture

Paid entitlements retain the highest priority. Marketing access and existing
compatibility grants retain their established behavior. Early Access is used as
the fallback only when billing is disabled and no regular active entitlement is
available.

## Boundaries

The grant does not bypass authentication, project membership, role permissions,
RLS, admin checks, or provider/customer separation. It only satisfies the
existing entitlement checks required to use the planning workspace.

When billing is enabled, the fallback is inactive. No payment record is
created, and no Early Access grant is converted into a paid subscription
automatically.
