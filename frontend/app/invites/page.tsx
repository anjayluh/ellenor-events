import { InvitesClientPage } from "../../components/ProtectedPages";
import { PortalShell } from "../../components/PortalShell";

export default function InvitesPage() {
  return (
    <PortalShell>
      <section className="hero compact">
        <p className="eyebrow">Event people</p>
        <h1>Team access</h1>
        <p>Invite your planning team and manage their event access.</p>
      </section>
      <InvitesClientPage />
    </PortalShell>
  );
}
