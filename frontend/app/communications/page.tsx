import { CommunicationsClientPage } from "../../components/CommunicationsClientPage";
import { PortalShell } from "../../components/PortalShell";

export default function CommunicationsPage() {
  return (
    <PortalShell>
      <section className="hero compact">
        <p className="eyebrow">Event people</p>
        <h1>Communications</h1>
        <p>Share decisions, reminders and planning notes with your team.</p>
      </section>
      <CommunicationsClientPage />
    </PortalShell>
  );
}
