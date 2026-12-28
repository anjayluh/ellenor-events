const ACTIVE_PROJECT_KEY = "eecs_active_project_id";
const ACTIVE_PROJECT_EVENT = "eecs-active-project-change";

export function getActiveProjectId(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem(ACTIVE_PROJECT_KEY);
}

export function setActiveProjectId(projectId: string) {
  if (typeof window === "undefined") return;
  if (window.localStorage.getItem(ACTIVE_PROJECT_KEY) === projectId) return;
  window.localStorage.setItem(ACTIVE_PROJECT_KEY, projectId);
  window.dispatchEvent(new Event(ACTIVE_PROJECT_EVENT));
}

export function clearActiveProjectId() {
  if (typeof window === "undefined") return;
  if (!window.localStorage.getItem(ACTIVE_PROJECT_KEY)) return;
  window.localStorage.removeItem(ACTIVE_PROJECT_KEY);
  window.dispatchEvent(new Event(ACTIVE_PROJECT_EVENT));
}

export function subscribeToActiveProjectChanges(callback: () => void) {
  if (typeof window === "undefined") return () => undefined;
  const onStorage = (event: StorageEvent) => {
    const url = new URL(window.location.href);
    if (url.searchParams.has("project") || /^\/events\/[a-f0-9-]{36}(?:\/|$)/i.test(url.pathname)) return;
    if (!event.key || event.key === ACTIVE_PROJECT_KEY) callback();
  };
  window.addEventListener(ACTIVE_PROJECT_EVENT, callback);
  window.addEventListener("storage", onStorage);
  return () => {
    window.removeEventListener(ACTIVE_PROJECT_EVENT, callback);
    window.removeEventListener("storage", onStorage);
  };
}
