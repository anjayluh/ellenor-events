"use client";

import { useCallback, useEffect, useState } from "react";
import { usePathname } from "next/navigation";
import { ApiError, apiGet } from "./api";
import { getActiveProjectId, setActiveProjectId, subscribeToActiveProjectChanges } from "./active-project";
import { cacheProjects, getCachedProjects } from "./project-cache";
import { getAccessToken, subscribeToAuthChanges } from "./session";
import type { Project } from "./types";

type ActiveProjectState = "anonymous" | "loading" | "ready" | "empty" | "selection_required" | "error";

function getQueryProjectId() {
  if (typeof window === "undefined") return null;
  const eventId = /^\/events\/([a-f0-9-]{36})(?:\/|$)/i.exec(window.location.pathname)?.[1];
  if (eventId) return eventId;
  return new URLSearchParams(window.location.search).get("project");
}

export function useActiveProject() {
  const pathname = usePathname();
  const [projects, setProjects] = useState<Project[]>([]);
  const [project, setProject] = useState<Project | null>(null);
  const [state, setState] = useState<ActiveProjectState>("loading");
  const [message, setMessage] = useState("");

  const load = useCallback(async () => {
    const token = getAccessToken();
    if (!token) {
      setProjects([]);
      setProject(null);
      setState("anonymous");
      return;
    }

    setState("loading");
    const cachedProjects = getCachedProjects();
    if (cachedProjects.length) {
      const preferredId = getQueryProjectId() || getActiveProjectId();
      const cachedProject = preferredId
        ? cachedProjects.find((item) => item.id === preferredId) ?? null
        : cachedProjects.length === 1 ? cachedProjects[0] : null;
      setProjects(cachedProjects);
      setProject(cachedProject);
    }
    try {
      const nextProjects = await apiGet<Project[]>("/projects", token);
      setProjects(nextProjects);
      cacheProjects(nextProjects);

      const storedProjectId = getActiveProjectId();
      const preferredProjectId = getQueryProjectId() || storedProjectId;
      const selectedProject = preferredProjectId ? nextProjects.find((item) => item.id === preferredProjectId) ?? null : null;

      if (selectedProject) {
        setProject(selectedProject);
        setMessage("");
        setState("ready");
      } else if (nextProjects.length === 1 && !preferredProjectId) {
        setProject(nextProjects[0]);
        setMessage("");
        setState("ready");
      } else if (nextProjects.length > 0) {
        setProject(null);
        setMessage(preferredProjectId ? "That event is not available to this account. Choose an event you belong to." : "Choose the event workspace for this action.");
        setState("selection_required");
      } else {
        setProject(null);
        setMessage("");
        setState("empty");
      }
    } catch (error) {
      if (error instanceof ApiError && error.status === 401) {
        setProjects([]);
        setProject(null);
        setMessage(error.message);
        setState("anonymous");
        return;
      }
      setMessage(error instanceof Error ? error.message : "Could not load your event access.");
      setState("error");
    }
  }, []);

  function selectProject(projectId: string) {
    const selectedProject = projects.find((item) => item.id === projectId) ?? null;
    if (!selectedProject) return;
    const url = new URL(window.location.href);
    if (url.searchParams.has("project")) {
      url.searchParams.set("project", projectId);
      url.searchParams.delete("function");
      window.history.replaceState(window.history.state, "", url);
    }
    setActiveProjectId(projectId);
    setProject(selectedProject);
    setMessage("");
    setState("ready");
  }

  useEffect(() => {
    void load();
    const unsubscribeAuth = subscribeToAuthChanges(() => void load());
    const unsubscribeProject = subscribeToActiveProjectChanges(() => void load());
    return () => {
      unsubscribeAuth();
      unsubscribeProject();
    };
  }, [load, pathname]);

  return { projects, project, state, message, selectProject, reload: load };
}
