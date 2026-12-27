# Ellenor Events System Redesign Progress

## Current execution checkpoint

### Visual and content refinement

- Replaced expandable vendor-card galleries with profile-first cards and a keyboard-accessible, full-size gallery. Shared image handling now shows unavailable states and avoids enlarging low-resolution images. No fabricated provider photographs were added.
- Standardised visible Vendors terminology, shortened event-page introductions and the event switcher, added illustrated Uganda-oriented planning steps to the landing page, and removed repetitive customer dashboard copy.
- Fixed shared hero text contrast and tablet hero layout; adjusted budget metric wrapping and provider form language.
- Local browser: inspected landing and vendor directory, profile and gallery (next/close), customer event overview and vendor workspace, and provider form. Checked desktop, 768px tablet and 390px mobile; the mobile event overview had no document overflow. No authorised admin fixture was available. Production was not changed or visually verified.
- Scoped visual judgement (not a product-wide score): navigation terminology 5→9/10, gallery interaction 4→8/10, shared hero contrast 3→9/10, tablet landing layout 4→8/10. Evidence: the original mixed labels, inline gallery, white-on-light heading and cramped tablet hero were reproduced in the local browser. Authentic provider photography remains dependent on source images.

### Supplier entry and marketplace reliability

- Final local checks: 252 backend tests passed; frontend lint, typecheck, smoke and production build passed. The rebuilt supplier form and task filters fit a 360px viewport without document overflow. The scoped diff check passed.
- Preview safety incident: a local database override took precedence over the intended test URL during a sign-in attempt. One synthetic QA user and its creation audit entry were created remotely; no matching named QA vendor rows were found. Following approval, those two records were removed and their absence verified. Local sign-in now rejects remote database binds, and Supabase mode rejects local tokens.

- Production reproduced: the public catalogue endpoint returned HTTP 500 `DATABASE_ERROR`. The prior cover lookup throws `MultipleResultsFound` if a provider has multiple public cover/profile images; read-only production inspection found ten such published providers. The local fix picks one deterministically ordered image and does not attach session credentials to public catalogue calls. No production schema or access policy changed.
- Event supplier entry now searches published profiles by name, category, location or active service and can shortlist a result without creating a provider. Manual entry remains private. Server-side review flags exact normalized names and possible matches, including Ugandan phone variants, without assuming shared contacts prove ownership. Exact and possible matches can be reused or explicitly kept separate. Creation rechecks matches under the event lock so stale confirmation does not silently create another duplicate.
- Local browser: public and signed-in marketplace browsing, profile and service viewing, genuine no-match state, a real local API outage and retry with the search preserved, registered shortlist reuse, manual supplier creation, formatting-only duplicate reuse, and explicit creation of a distinct supplier. Function assignment survived reload.
- Supplier identities: private customer-account directories support aliases and reuse across events. Verified-email, expiring, single-use invitations can link a provider without granting event membership. Authorized admins can mark records distinct or merge unlinked, non-conflicting identities with an audit entry. Linked or conflicting records require review. The local browser verified directory editing and admin merge; claim security was tested automatically, not through real email delivery.
- Supplier identity and claim migrations `202612240001` and `202612240002` were applied to the linked Supabase project and recorded remotely. Read-only verification confirmed both tables, RLS, and the event supplier identity column. Claim invitations have no direct client policies; access is through the authorized backend.
- Guest creation now suggests same-event name/contact matches without merging records or treating shared contacts as proof of identity. Automated tests cover event isolation. Manual supplier quotations can be approved and booked into the existing budget; venue spaces and supplier-linked tasks and documents use event-scoped relationships. The local browser verified a manual quote-to-booking flow and a supplier task in the checklist. Vercel reported successful deployment of `c2cb24b`; the production marketplace page and public catalogue returned HTTP 200. Authenticated production write journeys were not tested.
- Migration `202612240003_manual_supplier_quotes_and_spaces.sql` was recorded remotely. Read-only checks confirmed space RLS, its policy and the four scoped supplier constraints. Real document storage uploads and supplier invitation email delivery were not verified in the browser.

| Workflow | Status | Evidence and remaining work |
| --- | --- | --- |
| Navigation, marketplace and Early Access navigation | Pushed | `e064026` is on `origin/main`. Fixed event context switching and duplicate tabs, distinguished catalogue failure from an empty catalogue, and hid package links until billing is confirmed enabled. Verified the genuine empty catalogue locally; full provider and production browser journeys are pending. |
| Event functions and shared guests | Browser verified locally | Created an event, added two functions, edited a venue, added three guests, and assigned guests to either function or both. Reload confirmed three unique guests and two assignments per function. The workspace fit at 1440, 768 and 390 px; the mobile drawer opened and closed. |
| Function emails, RSVPs and attendance | Browser verified locally | One mock send consumed one unit of a disposable QA allowance. Signed out, opened a two-function invitation, accepted one and declined the other, then reloaded and verified both saved. Signed back in, checked updated counts and recorded an absence without changing the RSVP. API tests cover wrong-function, wrong-project and anonymous workspace access. No external email or payment was sent. |
| Next function and shared guest status | Browser verified locally | Verified a dated function appeared on the event overview at 09:30 EAT with the correct venue. The shared list displayed both function responses and the separate absence, and linked back to the corresponding function. The function’s confirmed filter showed only its attending guest. Event-wide legacy RSVP totals remain separate. |
| Function-specific checklist, programme and budget | Browser verified locally | Linked the existing records to optional functions using same-event foreign keys. Created and completed a Kwanjula task, scheduled and reloaded a programme item, and saved a UGX 150,000 planned / UGX 100,000 committed budget item. The expense disappeared under Church Ceremony and reappeared under Whole Event. API tests cover rejecting cross-event links and clearing a link without deleting the record. |
| Event suppliers and marketplace shortlist | Browser verified locally | A registered provider can be saved to an event once by stable provider ID. A manually entered supplier stays private and unlinked. A supplier can serve multiple functions through same-event foreign keys. Existing budget links and event-specific details remain independent of public profile edits. No supplier invitation or booking is sent by shortlisting. |
| Marketplace quotation, booking and budget commitment | Browser verified locally | A customer sent a local enquiry; the provider submitted UGX 425,000 and terms; the customer approved those terms, then confirmed a booking for the shortlisted supplier. The provider saw the booking and the budget commitment remained after reload with zero paid. Approval and booking require separate actions. Confirming twice returns the same booking and commitment. |
| Remaining supplier workflows | Partial | The quote flow covers registered marketplace providers; manual quote capture for unregistered suppliers and venue spaces remain open. Guest creation now suggests matches without merging. Administrative merges are limited to unlinked, non-conflicting identities. |
| Meetings, documents, reports, activity and remaining role journeys | Not verified in this pass | Existing modules remain in place. Complete the connected planning work and verify full browser journeys, including provider, committee and staff roles. |
| Function migrations and production release | Applied and deployed | After explicit approval, production recorded `202612230001` and `202612230002`. Ten existing events have ten functions, with no unmatched dates; RLS and three policies are present, and all three optional planning links are validated. `origin/main` is at `2982cb9`; GitHub CI and Vercel reported success. The live `/functions` route required sign-in; authenticated production writes were not tested. |
| Supplier migration and release | Applied and deployed | Supabase recorded explicitly approved migration `202612230003_event_suppliers.sql`. All 17 existing suppliers remained; RLS, three policies, two validated scope foreign keys and the event/provider uniqueness constraint were confirmed remotely. GitHub CI and Vercel reported success for pushed commit `20a3b05`. Authenticated production supplier writes were not tested. |
| Quotation migration and release | Applied and deployed; read-only production checks passed | Supabase recorded the explicitly approved migration `202612230004_vendor_quote_commitments.sql`. Three validated constraints, the approval trigger and RLS were confirmed. GitHub CI and Vercel succeeded for `c120830`. The tester signed in and read quotations, bookings and budget items; anonymous approval and confirmation both returned 401, and a customer received 403 from the provider inbox. No quotation, booking or budget record was created for production QA. |
| Production quotation write journey | Blocked on QA fixtures | The configured tester is a customer and owns no explicitly labelled QA event. There is no configured published QA provider login. Next: use an authorised QA event and published QA provider to submit a quote, approve it, confirm once, and verify the budget commitment and zero paid, without using customer records or moving money. |

### Database and compatibility

- `202612230001_project_functions.sql` adds `project_functions` and `project_function_guests`, project-scoped RLS, and foreign keys tying assignments and invitation links to the same project and guest.
- Existing events receive a default function preserving their title, type and date. Legacy guest and RSVP rows and links remain valid; their function memberships are not guessed. Intentional resends replace the guest link for the selected functions, not for unrelated functions.
- The migration ran in an isolated PostgreSQL instance with existing example events. Both dates were preserved, a family viewer saw only their own event's function and could not create one, and anonymous queries returned no rows. This was not a live Supabase check.
- The planning-link migration ran in the isolated browser database and added three composite project/function foreign keys. Its columns are nullable, so existing tasks, programme items and budget records retain their event-wide scope. It does not change billing or payment data.
- Local browser testing used real FastAPI writes in an isolated Postgres database, development authentication and mock email, not production Supabase Auth or real SMTP. Invitation usage no longer counts Early Access event usage as email usage; an actual invitation allowance is still required.
- Validation: 240 backend tests passed; frontend lint, typecheck, smoke and production build passed. No production browser verification was performed for this checkpoint.

### Supplier verification

- Changes: `project_vendors` now has an optional marketplace profile reference and retains its private details. `project_vendor_functions` associates one event vendor with any selected functions without creating provider accounts or canonical business records. The FastAPI vendor routes and provider-profile/supplier-detail screens reuse existing entitlement and permission checks.
- Local browser: saved a registered florist from the marketplace, assigned both Kwanjula and church ceremony, reloaded and confirmed both remained selected. Created an unregistered supplier without linking a profile. The supplier page did not overflow at 390 px.
- Local checks: 242 backend tests passed; frontend lint, typecheck, smoke and production build passed. Two simultaneous first-time requests returned one persisted supplier. A direct local RLS check returned no function assignments to an outsider.

### Quotation verification

- The provider quote editor and event quotations section reuse the existing enquiry API. The backend compares the terms submitted for approval to the current quote, separately checks booking and budget permissions, and creates both linked records in one transaction. Payment fields and SaaS billing are unchanged.
- Local persistence: the browser journey used the real API and isolated Postgres. Direct database verification rejected an edit to the approved amount and found one confirmed booking with UGX 425,000 committed and zero paid. The automated test covers stale terms, cross-event access, insufficient budget permissions, missing shortlist, replay and protected budget deletion.
- Final checks: 243 backend tests, frontend lint, typecheck, smoke, build and scoped diff check passed. The rebuilt budget screen showed the quotation source and hid Delete only for the booking-linked item.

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
