# Role and Entitlement Permission Matrix

## Role matrix

Legend: **R** = read, **W** = create/update, **D** = delete/archive, **—** = not granted by default, **P** = depends on explicit permission or visibility configuration.

| Capability | OWNER | PARTNER | COMMITTEE_CHAIR | COMMITTEE_MEMBER | FAMILY_VIEWER | GUEST_VIEWER |
|---|---:|---:|---:|---:|---:|---:|
| Event overview/details | R/W | R/W | R/W | R | R | R |
| Team access | R/W/D | R/W/D | R/W/D | — | — | — |
| Meetings | R/W/D | R/W/D | R/W/D | R/W | R | R |
| Timeline | R/W/D | R/W/D | R/W/D | R/P | R | R |
| Tasks | R/W/D | R/W/D | R/W/D | R/W/D | R | — |
| Vendors | R/W/D | R/W/D | R/W/D | R/P | P/R | — |
| Guests/invitations | R/W/D | R/W/D | R/W/D | P | — | — |
| Budget editing | R/W/D | R/W/D | P | — | — | — |
| Budget viewing | R | R | P | P | P/contribution | — |
| Communications | R/W/archive | R/W/archive | R/W/archive | R/P | R | — |
| Documents | R/W/archive | R/W/archive | R/W/archive | R/P | R/P | — |
| Reports/exports | R | R | R | R | R | R |

The backend is authoritative. Frontend visibility is an affordance and must not be treated as the security boundary.

## Account and platform matrix

| User state/role | Account access | Event access | Billing | Platform area |
|---|---|---|---|---|
| Anonymous | Public only | None | Public package catalogue only | None |
| `EVENT_OWNER` | Own customer account(s) | Projects where member | Own account subscriptions/payments | No admin by default |
| `SERVICE_PROVIDER` | Own provider account | Provider-authorized bookings, not owner workspace by default | No customer package access unless separately configured | `/vendor-portal` |
| `SUPER_ADMIN` | Staff/admin account | Platform administrative visibility | Platform billing visibility if permitted | `/admin`, `/staff` |
| Other staff roles | Staff account | Operational data according to permissions | Selected billing/catalog visibility | `/admin` and/or `/staff` |

## Subscription lifecycle and write access

| Effective state | Reads | Paid writes | Customer action |
|---|---|---|---|
| Active | Allowed | Allowed if role/entitlement permits | Continue planning |
| Expiring soon | Allowed | Allowed | Renew before period end |
| Past due within configured grace | Allowed | Policy-controlled grace access | Resolve payment |
| Expired | Existing data remains available according to read-only policy | Blocked with structured payment-required response | Renew package |
| Failed/cancelled/incomplete | Billing records visible | No paid entitlement activation | Retry or choose package |

The backend evaluates the effective lifecycle against the current UTC instant. Daily maintenance synchronizes stored status and reminders; it is not the only authorization mechanism.

## Entitlement enforcement

- Event creation uses the `events` entitlement.
- Guest creation uses the guest entitlement.
- Invitation sending uses the monthly invitation-email entitlement.
- Vendor creation uses the vendor entitlement.
- Other module-specific limits are resolved by the existing entitlement service.
- The frontend never supplies authoritative quantities, prices, currencies, account ownership, or quota allowances.
- Exhausted finite entitlements return structured business errors and do not create over-limit records.

## Cross-tenant rules

- Every project resource is scoped by `project_id` and membership.
- Member, guest, vendor, task, timeline, communication, document, meeting and budget IDs are checked against the requested project.
- Public RSVP tokens affect only the invitation and guest represented by the token.
- Provider portal records are scoped to the authenticated provider.
- Admin access is permission-backed and cannot be obtained by ordinary customer navigation.
