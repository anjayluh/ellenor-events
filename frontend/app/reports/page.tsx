import { PortalShell } from "../../components/PortalShell";
import { ReportsClientPage } from "../../components/ReportsClientPage";

export default function ReportsPage() {
  return (
    <PortalShell>
      <section className="hero compact">
        <p className="eyebrow">Event resources</p>
        <h1>Event reports</h1>
        <p>Review planning progress across your event in one place.</p>
      </section>
      <ReportsClientPage />
    </PortalShell>
  );
}
