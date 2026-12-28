import { PageHeading } from "../../components/PageHeading";
import { PortalShell } from "../../components/PortalShell";
import { TasksClientPage } from "../../components/TasksClientPage";

export default function TasksPage() {
  return (
    <PortalShell>
      <PageHeading eyebrow="Event planning" title="Checklist" description="Assign responsibilities and track what needs to be done." />
      <TasksClientPage />
    </PortalShell>
  );
}
