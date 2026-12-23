"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { EventDashboard } from "../../../components/EventDashboard";
import { PortalShell } from "../../../components/PortalShell";
import { StateBlock } from "../../../components/StateBlock";
import { ApiError, apiGet } from "../../../lib/api";
import { getAccessToken } from "../../../lib/session";
import type { Project } from "../../../lib/types";

export default function EventPage() {
  const params = useParams<{ projectId: string }>();
  const [project, setProject] = useState<Project | null>(null);
  const [state, setState] = useState<"anonymous" | "loading" | "ready" | "error">("loading");

  useEffect(() => {
    let active = true;
    const token = getAccessToken();
    if (!token) { setState("anonymous"); return; }
    setState("loading");
    void apiGet<Project>(`/projects/${params.projectId}`, token)
      .then((data) => { if (active) { setProject(data); setState("ready"); } })
      .catch((error) => { if (active) setState(error instanceof ApiError && error.status === 401 ? "anonymous" : "error"); });
    return () => { active = false; };
  }, [params.projectId]);

  return (
    <PortalShell>
      {state === "anonymous" ? <StateBlock title="Sign in required" message="Sign in to continue to this event workspace." /> : null}
      {state === "loading" ? <StateBlock title="Loading event" message="Preparing the latest event details." /> : null}
      {state === "error" ? <StateBlock title="Event not found" message="The event could not be loaded for your account." /> : null}
      {state === "ready" && project?.id === params.projectId ? <EventDashboard key={project.id} project={project} /> : null}
    </PortalShell>
  );
}
