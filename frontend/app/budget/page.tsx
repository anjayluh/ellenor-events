import { PortalShell } from "../../components/PortalShell";
import { BudgetTableClientPage } from "../../components/BudgetTableClientPage";

export default function BudgetPage() {
  return (
    <PortalShell>
      <section className="hero compact">
        <p className="eyebrow">Event resources</p>
        <h1>Event budget</h1>
        <p>Track planned costs, payments, balances and upcoming due dates.</p>
      </section>
      <BudgetTableClientPage />
    </PortalShell>
  );
}
