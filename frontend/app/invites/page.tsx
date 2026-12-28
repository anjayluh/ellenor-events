import { PageHeading } from "../../components/PageHeading";
import { InvitesClientPage } from "../../components/ProtectedPages";
import { PortalShell } from "../../components/PortalShell";

export default function InvitesPage() {
  return (
    <PortalShell>
      <PageHeading eyebrow="Event people" title="Team access" description="Invite your planning team and manage their event access." />
      <InvitesClientPage />
    </PortalShell>
  );
}
