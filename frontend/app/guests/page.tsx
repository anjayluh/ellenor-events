import { GuestInvitesClientPage } from "../../components/GuestInvitesClientPage";
import { PortalShell } from "../../components/PortalShell";

export default function GuestsPage() {
  return (
    <PortalShell>
      <section className="hero compact">
        <p className="eyebrow">Event people</p>
        <h1>Guests and RSVPs</h1>
        <p>Organise your guest list, send invitations and track responses.</p>
      </section>
      <GuestInvitesClientPage />
    </PortalShell>
  );
}
