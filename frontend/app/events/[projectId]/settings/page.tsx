"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { PortalShell } from "../../../../components/PortalShell";
import { StateBlock } from "../../../../components/StateBlock";
import { EventSettings } from "../../../../components/EventSettings";
import { apiGet } from "../../../../lib/api";
import { getAccessToken } from "../../../../lib/session";
import type { Project } from "../../../../lib/types";

export default function EventSettingsPage() {
  const params = useParams<{ projectId: string }>();
  const [project, setProject] = useState<Project | null>(null);
  const [state, setState] = useState<"loading" | "ready" | "error">("loading");

  useEffect(() => {
    let active = true;
    const token = getAccessToken();
    if (!token) { setState("error"); return; }
    setState("loading");
    void apiGet<Project>(`/projects/${params.projectId}`, token)
      .then((data) => { if (active) { setProject(data); setState("ready"); } })
      .catch(() => { if (active) setState("error"); });
    return () => { active = false; };
  }, [params.projectId]);

  return <PortalShell>
    {state === "loading" ? <StateBlock title="Loading event settings" message="Preparing your event details." /> : null}
    {state === "error" ? <StateBlock title="Event unavailable" message="Sign in or return to your events and try again." /> : null}
    {state === "ready" && project?.id === params.projectId ? <EventSettings key={project.id} project={project} /> : null}
  </PortalShell>;
}
