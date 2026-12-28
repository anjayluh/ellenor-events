import { PageHeading } from "../../components/PageHeading";
import { PortalShell } from "../../components/PortalShell";
import { StaffClientPage } from "../../components/ProtectedPages";

export default function StaffPage() {
  return (
    <PortalShell>
      <PageHeading eyebrow="Ellenor Events Team" title="Staff overview" description="Review active events, risk alerts and follow-up activity." />
      <StaffClientPage />
    </PortalShell>
  );
}
