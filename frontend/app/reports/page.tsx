import { PageHeading } from "../../components/PageHeading";
import { PortalShell } from "../../components/PortalShell";
import { ReportsClientPage } from "../../components/ReportsClientPage";

export default function ReportsPage() {
  return (
    <PortalShell>
      <PageHeading eyebrow="Event resources" title="Event reports" description="Review planning progress across your event in one place." />
      <ReportsClientPage />
    </PortalShell>
  );
}
