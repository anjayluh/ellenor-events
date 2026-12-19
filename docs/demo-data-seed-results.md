# Demo Data Seed Results

## Account verification

The configured database contains the requested owner identity
`anjayluhgags.wakabi@gmail.com` and an active customer account named
`Gags Wakabi Account`. The owner and account IDs were verified from the
configured database without printing credentials or tokens.

## Current result

The Ugandan demo ecosystem has **not** been seeded into that account yet. No
demo projects, providers, guests, invitations, budgets, tasks, timelines or
communications are being claimed as created by this work.

The seeder remains production-blocked and requires an isolated database (or an
explicitly approved, narrowly scoped production write). It also requires a
browser session to verify the resulting records in the deployed UI. Neither is
available in this workspace.

## Safety boundary

The seeder:

- requires `--confirm SEED_ISOLATED_DEMO_DATA`;
- refuses `ENVIRONMENT=production`;
- requires `DEMO_SEED_ALLOW_PRODUCTION=true` for any explicitly approved remote
  execution;
- accepts the verified owner and customer-account IDs for scoped seeding;
- never creates passwords, sends email, creates payment records, or creates
  subscriptions;
- labels created records as demo data and uses stable IDs for idempotent reruns.

The pending code change adds support for an existing account and clearly
labelled unlinked demo profile rows. It does not itself write to the database.
