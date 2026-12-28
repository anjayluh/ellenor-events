import { PageHeading } from "../../components/PageHeading";
import { PortalShell } from "../../components/PortalShell";
import { VendorsClientPage } from "../../components/VendorsClientPage";

export default function VendorsPage() {
  return (
    <PortalShell>
      <PageHeading eyebrow="Event resources" title="Event vendors" description="Track suppliers, quotations, bookings and linked budget items." />
      <VendorsClientPage />
    </PortalShell>
  );
}
