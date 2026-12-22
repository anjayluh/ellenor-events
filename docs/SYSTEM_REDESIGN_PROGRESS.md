# Ellenor Events System Redesign Progress

## Scope

Transform the platform into a coherent Ugandan event-planning workspace and provider marketplace while preserving existing accounts, events, billing, permissions, RLS and customer data.

## Existing architecture findings

- Next.js frontend routes render through `PortalShell`.
- FastAPI remains the application API boundary for protected data.
- `projects` are the event/workspace records.
- Existing project roles and permissions govern planning access.
- Provider profiles, portfolio records, bookings and the vendor catalogue already exist.
- The vendor catalogue migration `202612210001_vendor_service_catalogue.sql` is applied remotely by direct `psql`; its schema is verified, but the migration-history row was not manually altered.

## Completed in this phase

- Added provider catalogue APIs for services, packages, media and enquiries.
- Added dedicated provider detail pages with category-specific catalogue presentation.
- Added marketplace search, category filtering and provider imagery support.
- Added provider portal catalogue management.
- Seeded isolated Ugandan provider catalogues and sample media.
- Replaced the repeated event tab strip with a persistent contextual workspace sidebar.
- Removed the repeated large module hero treatment at the shared compact-hero source.
- Added a shared purple, gold, warm-neutral visual system and locally grounded landing copy.
- Added public About, Services, Contact, FAQ, Privacy and Terms routes with a consistent public footer.

## Current route inventory

- Public/auth: `/`, `/login`, `/register`, `/forgot-password`, `/reset-password`, `/packages`, `/vendor-marketplace`, `/vendor-marketplace/[vendorUserId]`.
- Customer workspace: `/`, `/events/[projectId]`, `/tasks`, `/guests`, `/vendors`, `/budget`, `/timeline`, `/meetings`, `/communications`, `/documents`, `/reports`, `/invites`, `/account`.
- Provider workspace: `/vendor-portal`.
- Administration: `/admin`, `/staff`.

## Partially complete

- The new shell is implemented for authenticated pages, but each planning module still has its own existing interaction layout and needs a visual/UX pass.
- Provider imagery currently uses seeded sample URLs rather than durable generated storage assets.
- Public content routes are implemented locally and pushed, but are awaiting the production deployment to serve them.

## Outstanding work

- Complete richer public homepage sections and verify the public pages physically after Vercel deploys the latest commit.
- Refine each event module into the shared workspace patterns.
- Finish provider profile/social/portfolio management where supported by the existing schema.
- Audit admin/staff navigation and operational workflows.
- Add focused browser evidence for desktop/mobile journeys after the latest deployment is live.
- Verify Vercel is serving the latest pushed commit rather than the earlier deployment.

## Validation

- Backend: `229 passed` before this shell-only change.
- Frontend lint/typecheck/build/smoke: passed before this shell-only change.
- `git diff --check`: passed before this shell-only change.
- Browser verification of the new shell: pending deployment of the latest commit.

## Deployment status

Commits `18bd6dc`, `308dd6e`, `434e14b`, `c3ff957`, `eb95dde`, `dd064d9` and `e1683e6` are pushed to `origin/main`. The provider-detail route now returns `200`, but production still returns `404` for `/about`, `/services`, `/contact`, `/faq`, `/privacy` and `/terms`, so Vercel is not yet serving the latest public-route deployment.
