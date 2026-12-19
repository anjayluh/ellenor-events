# Customer Dashboard Design Rationale

## Removed

- The Early Access dashboard no longer presents a subscription card, pending
  payment language, monthly pricing, renewal dates or billing calls to action.
- Repeated package and access explanations were removed from the first view.
- Empty metric-like cards were replaced with a clear next step.

## Retained

- The customer account name and a small Early Access label.
- Real event records, roles, dates and statuses.
- The existing event creation form and authenticated API flow.
- Package and billing infrastructure for the future enabled modes.

## Moved and redesigned

- Event workspaces now appear immediately after the header as the primary
  planning surface.
- A compact “Next step” panel supports first-time and returning customers.
- Account usage is shown only when there is meaningful entitlement data.
- Billing remains available only when billing is enabled, and direct `/billing`
  access during Early Access is reassuring rather than transactional.

## Why

Customers come to Ellenor Events to work on an event, not to interpret
internal billing state. The first viewport now answers “which event am I
planning?” and “what should I do next?” before secondary account information.
The hierarchy uses fewer, purposeful surfaces and leaves the detailed planning
modules inside the event workspace where they belong.
