import { PageHeading } from "../../../components/PageHeading";
import { InviteAcceptance } from "../../../components/InviteAcceptance";
import { PortalShell } from "../../../components/PortalShell";

type InvitePageProps = {
  params: Promise<{ token: string }>;
};

export default async function InvitePage({ params }: InvitePageProps) {
  const { token } = await params;

  return (
    <PortalShell>
      <PageHeading eyebrow="Invitation" title="You have been invited to help coordinate an event." description="Confirm your details to connect this invitation to your Ellenor Events account." />
      <InviteAcceptance token={token} />
    </PortalShell>
  );
}
