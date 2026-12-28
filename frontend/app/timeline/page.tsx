import { PageHeading } from "../../components/PageHeading";
import { PortalShell } from "../../components/PortalShell";
import { TimelineClientPage } from "../../components/TimelineClientPage";

export default function TimelinePage() {
  return (
    <PortalShell>
      <PageHeading eyebrow="Event planning" title="Event timeline" description="Schedule ceremonies, travel and other moments. See who is responsible and spot overlapping activities." />
      <TimelineClientPage />
    </PortalShell>
  );
}
