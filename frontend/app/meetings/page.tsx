import { PageHeading } from "../../components/PageHeading";
import { PortalShell } from "../../components/PortalShell";
import { MeetingsWorkspace } from "../../components/MeetingsWorkspace";

export default function MeetingsPage() {
  return (
    <PortalShell>
      <PageHeading eyebrow="Event planning" title="Meetings" description="Keep meeting notes, decisions and follow-ups together." />
      <MeetingsWorkspace />
    </PortalShell>
  );
}
