import { PortalShell } from "../../components/PortalShell";
import { TasksClientPage } from "../../components/TasksClientPage";

export default function TasksPage() {
  return (
    <PortalShell>
      <section className="hero compact">
        <p className="eyebrow">Event planning</p>
        <h1>Checklist</h1>
        <p>Assign responsibilities and track what needs to be done.</p>
      </section>
      <TasksClientPage />
    </PortalShell>
  );
}
