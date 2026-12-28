import assert from 'node:assert/strict';
import { existsSync, readFileSync } from 'node:fs';
import { join } from 'node:path';

const root = process.cwd();

const requiredRoutes = [
  'app/page.tsx',
  'app/login/page.tsx',
  'app/meetings/page.tsx',
  'app/timeline/page.tsx',
  'app/budget/page.tsx',
  'app/committee/page.tsx',
  'app/vendors/page.tsx',
  'app/communications/page.tsx',
  'app/invites/page.tsx',
  'app/staff/page.tsx',
  'app/invite/[token]/page.tsx',
  'app/guests/page.tsx',
  'app/functions/page.tsx',
  'app/guest-rsvp/[token]/page.tsx',
];

for (const route of requiredRoutes) {
  assert.ok(existsSync(join(root, route)), `Missing expected route: ${route}`);
}

for (const asset of [
  'app/favicon.ico',
  'app/icon.png',
  'app/apple-icon.png',
  'public/assets/ellenor-events-logo.png',
  'public/assets/ellenor-events-logo-64.png',
]) {
  assert.ok(existsSync(join(root, asset)), `Missing expected brand asset: ${asset}`);
}

const shell = readFileSync(join(root, 'components/PortalShell.tsx'), 'utf8');
assert.match(shell, /AuthNav/, 'Portal shell should delegate navigation to auth-aware client nav');
assert.match(shell, /ellenor-events-logo-64\.png/, 'Portal shell should render the Ellenor Events logo');

const authNav = readFileSync(join(root, 'components/AuthNav.tsx'), 'utf8');
assert.doesNotMatch(authNav, /href="\/meetings"|href="\/budget"|href="\/committee"|href="\/vendors"|href="\/invites"/, 'Global nav should not expose event-scoped sections without an event context');
assert.doesNotMatch(authNav, /navPlaceholder/, 'Admin navigation should not render unless admin access is confirmed');
assert.match(authNav, /billingEnabled/, 'Authenticated navigation should know whether billing is enabled');
assert.match(authNav, /billingEnabled === true/, 'Packages and Billing links should render only after billing is confirmed enabled');

const dashboard = readFileSync(join(root, 'components/CustomerDashboard.tsx'), 'utf8');
assert.match(dashboard, /PlanningIllustration/, 'Landing should include the illustrated planning journey');
const directory = readFileSync(join(root, 'components/VendorMarketplacePage.tsx'), 'utf8');
assert.match(directory, /View profile/, 'Vendor cards should link to the full profile');
assert.doesNotMatch(directory, />Gallery</, 'Vendor cards should not expand an inline gallery');
const gallery = readFileSync(join(root, 'components/ProviderGallery.tsx'), 'utf8');
assert.match(gallery, /showModal/, 'Provider galleries should open a full-size dialog');
assert.match(gallery, /Previous/, 'Provider galleries should support navigation');
assert.match(dashboard, /isEarlyAccess/, 'Customer dashboard should identify Early Access explicitly');
assert.match(dashboard, /!isEarlyAccess/, 'Paid subscription content should be conditional during Early Access');
assert.match(dashboard, /Your events/, 'Customer dashboard should prioritise event workspaces');

const billingPage = readFileSync(join(root, 'components/BillingClientPage.tsx'), 'utf8');
assert.match(billingPage, /Billing.*needed during Early Access/, 'Direct billing access should be reassuring during Early Access');

const api = readFileSync(join(root, 'lib/api.ts'), 'utf8');
assert.match(api, /Authorization/, 'API client should support bearer authorization');
assert.match(api, /API_BASE_URL/, 'API client should use the configured API base URL');
assert.match(api, /expireSession/, 'API client should expire local sessions when authenticated requests return 401');
assert.match(api, /startSessionLifecycle/, 'API client should proactively refresh sessions in the background');
assert.match(api, /REFRESH_LOCK_KEY/, 'API client should coordinate refresh-token rotation across tabs');
assert.match(api, /recovery_triggered/, 'API client should record safe authentication recovery diagnostics');
assert.match(api, /isPublicPath/, 'API client should not attach stale bearer tokens to public auth and invite endpoints');
assert.match(api, /apiDelete/, 'API client should support resource deletion endpoints');

const vercelConfig = JSON.parse(readFileSync(join(root, '..', 'vercel.json'), 'utf8'));
assert.equal(vercelConfig.services.frontend.root, 'frontend', 'Vercel frontend service should build from frontend/');
assert.equal(vercelConfig.services.backend.root, 'backend', 'Vercel backend service should build from backend/');
assert.equal(vercelConfig.services.backend.entrypoint, 'app.main:app', 'Vercel backend service should use the actual FastAPI entrypoint');
assert.ok(vercelConfig.rewrites.some((rewrite) => rewrite.source === '/projects' && rewrite.destination.service === 'backend'), 'Vercel rewrites should expose backend collection routes');
for (const source of ['/auth/(.*)', '/billing/(.*)', '/catalog/(.*)', '/customer-accounts', '/customer-accounts/(.*)', '/projects', '/projects/(.*)', '/invites/(.*)', '/guest-invites/(.*)', '/guest-rsvps/(.*)', '/vendors/(.*)', '/staff/(.*)', '/admin/(.*)']) {
  assert.ok(vercelConfig.rewrites.some((rewrite) => rewrite.source === source && rewrite.destination.service === 'backend'), `Vercel rewrites should route ${source} to the backend service`);
}
assert.ok(vercelConfig.rewrites.at(-1)?.destination.service === 'frontend', 'Vercel catch-all rewrite should route to the frontend service');

const session = readFileSync(join(root, 'lib/session.ts'), 'utf8');
assert.match(session, /localStorage/, 'Session helpers should persist browser auth state');
assert.match(session, /clearActiveProjectId/, 'Logout should clear the selected event workspace');
assert.match(session, /getAccessToken\(\)/, 'Session user lookup should require an access token');
assert.match(session, /consumeSessionNotice/, 'Expired sessions should produce a user-facing notice');
assert.match(session, /BroadcastChannel/, 'Session helpers should coordinate authentication changes across tabs');
assert.match(session, /eecs_session_expires_at/, 'Session helpers should persist access-token expiry metadata');

const activeProjectHook = readFileSync(join(root, 'lib/useActiveProject.ts'), 'utf8');
assert.match(activeProjectHook, /eecs_active_project_id|getActiveProjectId/, 'Feature pages should use the active event workspace instead of the first project');
assert.match(activeProjectHook, /selection_required/, 'Feature pages should require an event selection when no event is active');
assert.match(activeProjectHook, /status === 401/, 'Event workspace loading should treat 401 responses as signed-out state');

const guestPage = readFileSync(join(root, 'components/GuestInvitesClientPage.tsx'), 'utf8');
assert.match(guestPage, /\/projects\/\$\{project\.id\}\/guests/, 'Guests page should use the project-scoped guests API');
assert.match(guestPage, /guest_usage|invitation_email_usage/, 'Guests page should show package usage for guests and invitation emails');
assert.match(guestPage, /Send invitation|Resend invitation/, 'Guests page should expose invitation sending actions');

const functionsPage = readFileSync(join(root, 'components/EventFunctionsPage.tsx'), 'utf8');
assert.match(functionsPage, /functions\/guest-counts/, 'Functions should use server-side guest counts');
assert.match(functionsPage, /function_ids: \[item.id\]/, 'Function invitations should send only the selected function');

const protectedPages = readFileSync(join(root, 'components/ProtectedPages.tsx'), 'utf8');
assert.match(protectedPages, /InvitesClientPage/, 'Authenticated users should have an invite management screen');
assert.match(protectedPages, /delivery_channel: "email"/, 'Invite creation should default to email delivery');
assert.match(protectedPages, /ActiveEventSwitcher/, 'Event-scoped pages should visibly show the selected event context');
assert.match(protectedPages, /Decision stage/, 'Vendor status should be shown as user-facing decision stage language');
assert.match(protectedPages, /apiDelete/, 'Meetings, tasks, and vendors should expose backend delete actions in the UI');

const activeEventSwitcher = readFileSync(join(root, 'components/ActiveEventSwitcher.tsx'), 'utf8');
assert.match(activeEventSwitcher, /Back to event details/, 'Event-scoped pages should provide a direct path back to the selected event dashboard');
assert.match(activeEventSwitcher, /href=\{`\/events\/\$\{activeProjectId\}`\}/, 'Back-to-event link should target the active event dashboard');
assert.match(activeEventSwitcher, /data-icon="←"/, 'Back-to-event link should include a directional icon for scanability');

const eventDashboard = readFileSync(join(root, 'components/EventDashboard.tsx'), 'utf8');
assert.match(eventDashboard, /\/settings/, 'Event dashboard should link to event settings');
assert.match(eventDashboard, /role=PARTNER/, 'Event dashboard should link to partner invitations');
const eventSettings = readFileSync(join(root, 'components/EventSettings.tsx'), 'utf8');
assert.match(eventSettings, /Save changes/, 'Event settings should allow permitted users to edit details');
assert.match(eventSettings, /Archive event/, 'Event settings should expose safe event archival instead of silent deletion');
assert.match(eventSettings, /apiPatch/, 'Event settings should persist changes');
assert.match(eventDashboard, /resourceCard/, 'Event dashboard cards should opt into shared card alignment');
assert.match(eventDashboard, /timeline\/summary|View Timeline/, 'Event dashboard should surface timeline summary and navigation');

const styles = readFileSync(join(root, 'app/styles.css'), 'utf8');
assert.match(styles, /resourceCard/, 'Styles should provide shared resource card alignment');
assert.match(styles, /data-icon/, 'Styles should align icon-enhanced action buttons consistently');

console.log('Frontend smoke test passed');

const loginForm = readFileSync(join(root, 'components/LoginForm.tsx'), 'utf8');
assert.match(loginForm, /password/, 'Login form should collect password for Supabase email auth');
assert.match(loginForm, /auth-confirm-password/, 'Signup should ask users to confirm their password');
assert.match(loginForm, /Show password/, 'Login form should offer password visibility control');
assert.doesNotMatch(loginForm, /demo-token/, 'Login form should not save demo sessions');
assert.match(loginForm, /Check your email to confirm your account/, 'Signup should explain email confirmation next steps');
assert.match(loginForm, /confirmation link/, 'Signup should tell users where to confirm their account');
assert.match(loginForm, /already has an account/, 'Signup should explain when an email is already registered');

const homePage = readFileSync(join(root, 'app/page.tsx'), 'utf8');
assert.doesNotMatch(homePage, /demoProjects/, 'Home page should not expose demo project data to anonymous users');
