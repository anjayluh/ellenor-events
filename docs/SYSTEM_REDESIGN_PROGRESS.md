# Ellenor Events System Redesign Progress

## Current execution checkpoint

| Workflow | Status | Evidence and remaining work |
| --- | --- | --- |
| Navigation, marketplace and Early Access navigation | Pushed | `e064026` is on `origin/main`. Fixed event context switching and duplicate tabs, distinguished catalogue failure from an empty catalogue, and hid package links until billing is confirmed enabled. Verified the genuine empty catalogue locally; full provider and production browser journeys are pending. |
| Event functions and shared guests | Browser verified locally | Created an event, added two functions, edited a venue, added three guests, and assigned guests to either function or both. Reload confirmed three unique guests and two assignments per function. The workspace fit at 1440, 768 and 390 px; the mobile drawer opened and closed. |
| Function emails, RSVPs and attendance | Browser verified locally | One mock send consumed one unit of a disposable QA allowance. Signed out, opened a two-function invitation, accepted one and declined the other, then reloaded and verified both saved. Signed back in, checked updated counts and recorded an absence without changing the RSVP. API tests cover wrong-function, wrong-project and anonymous workspace access. No external email or payment was sent. |
| Next function and shared guest status | Browser verified locally | Verified a dated function appeared on the event overview at 09:30 EAT with the correct venue. The shared list displayed both function responses and the separate absence, and linked back to the corresponding function. The function’s confirmed filter showed only its attending guest. Event-wide legacy RSVP totals remain separate. |
| Function-specific checklist, programme and budget | Browser verified locally | Linked the existing records to optional functions using same-event foreign keys. Created and completed a Kwanjula task, scheduled and reloaded a programme item, and saved a UGX 150,000 planned / UGX 100,000 committed budget item. The expense disappeared under Church Ceremony and reappeared under Whole Event. API tests cover rejecting cross-event links and clearing a link without deleting the record. |
| Connected vendor workflow | Incomplete | Existing marketplace/provider discovery and enquiries remain. The next implementation task is a stable marketplace-provider link on event-side suppliers, then quotation comparison, approval, booking and explicit budget commitments. |
| Meetings, documents, reports, activity and remaining role journeys | Not verified in this pass | Existing modules remain in place. Complete the connected planning work and verify full browser journeys, including provider, committee and staff roles. |
| Function migrations and production release | Blocked | Verified the linked catalogue schema, reconciled the ledger entry for `202612210001` without rerunning its SQL, and confirmed the dry run listed only `202612230001_project_functions.sql` before the planning-link migration was added. Applying the new production migration requires explicit approval. `202612230002_function_planning_links.sql` is also now ready locally; do not push its dependent application changes until it is applied and verified. |

### Database and compatibility

- `202612230001_project_functions.sql` adds `project_functions` and `project_function_guests`, project-scoped RLS, and foreign keys tying assignments and invitation links to the same project and guest.
- Existing events receive a default function preserving their title, type and date. Legacy guest and RSVP rows and links remain valid; their function memberships are not guessed. Intentional resends replace the guest link for the selected functions, not for unrelated functions.
- The migration ran in an isolated PostgreSQL instance with existing example events. Both dates were preserved, a family viewer saw only their own event's function and could not create one, and anonymous queries returned no rows. This was not a live Supabase check.
- The planning-link migration ran in the isolated browser database and added three composite project/function foreign keys. Its columns are nullable, so existing tasks, programme items and budget records retain their event-wide scope. It does not change billing or payment data.
- Local browser testing used real FastAPI writes in an isolated Postgres database, development authentication and mock email, not production Supabase Auth or real SMTP. Invitation usage no longer counts Early Access event usage as email usage; an actual invitation allowance is still required.
- Validation: 240 backend tests passed; frontend lint, typecheck, smoke and production build passed. No production browser verification was performed for this checkpoint.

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
