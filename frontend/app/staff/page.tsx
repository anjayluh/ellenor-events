import { PortalShell } from "../../components/PortalShell";
import { StaffClientPage } from "../../components/ProtectedPages";

export default function StaffPage() {
  return (
    <PortalShell>
      <section className="hero compact">
        <p className="eyebrow">Ellenor Events Team</p>
        <h1>Staff overview</h1>
        <p>Review active events, risk alerts and follow-up activity.</p>
      </section>
      <StaffClientPage />
    </PortalShell>
  );
}
