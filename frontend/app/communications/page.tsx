import { PageHeading } from "../../components/PageHeading";
import { CommunicationsClientPage } from "../../components/CommunicationsClientPage";
import { PortalShell } from "../../components/PortalShell";

export default function CommunicationsPage() {
  return (
    <PortalShell>
      <PageHeading eyebrow="Event people" title="Communications" description="Share decisions, reminders and planning notes with your team." />
      <CommunicationsClientPage />
    </PortalShell>
  );
}
