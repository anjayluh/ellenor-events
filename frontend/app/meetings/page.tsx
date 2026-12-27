import { PortalShell } from "../../components/PortalShell";
import { MeetingsWorkspace } from "../../components/MeetingsWorkspace";

export default function MeetingsPage() {
  return (
    <PortalShell>
      <section className="hero compact">
        <p className="eyebrow">Event planning</p>
        <h1>Meetings</h1>
        <p>Keep meeting notes, decisions and follow-ups together.</p>
      </section>
      <MeetingsWorkspace />
    </PortalShell>
  );
}
