import { PageHeading } from "../../components/PageHeading";
import { GuestInvitesClientPage } from "../../components/GuestInvitesClientPage";
import { PortalShell } from "../../components/PortalShell";

export default function GuestsPage() {
  return (
    <PortalShell>
      <PageHeading eyebrow="Event people" title="Guests and RSVPs" description="Organise your guest list, send invitations and track responses." />
      <GuestInvitesClientPage />
    </PortalShell>
  );
}
