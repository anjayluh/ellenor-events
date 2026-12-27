import { PortalShell } from "../../components/PortalShell";
import { TimelineClientPage } from "../../components/TimelineClientPage";

export default function TimelinePage() {
  return (
    <PortalShell>
      <section className="hero compact">
        <p className="eyebrow">Event planning</p>
        <h1>Event timeline</h1>
        <p>Schedule ceremonies, travel and other moments. See who is responsible and spot overlapping activities.</p>
      </section>
      <TimelineClientPage />
    </PortalShell>
  );
}
