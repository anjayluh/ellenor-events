import { PortalShell } from "../../components/PortalShell";
import { VendorsClientPage } from "../../components/VendorsClientPage";

export default function VendorsPage() {
  return (
    <PortalShell>
      <section className="hero compact">
        <p className="eyebrow">Event resources</p>
        <h1>Event vendors</h1>
        <p>Track suppliers, quotations, bookings and linked budget items.</p>
      </section>
      <VendorsClientPage />
    </PortalShell>
  );
}
