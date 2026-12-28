import { PageHeading } from "../../components/PageHeading";
import { PortalShell } from "../../components/PortalShell";
import { BudgetTableClientPage } from "../../components/BudgetTableClientPage";

export default function BudgetPage() {
  return (
    <PortalShell>
      <PageHeading eyebrow="Event resources" title="Event budget" description="Track planned costs, payments, balances and upcoming due dates." />
      <BudgetTableClientPage />
    </PortalShell>
  );
}
