import type { AuthToken, AuthUser } from "./types";
import { clearActiveProjectId } from "./active-project";
import { clearCachedProjects } from "./project-cache";

const TOKEN_KEY = "eecs_access_token";
const REFRESH_TOKEN_KEY = "eecs_refresh_token";
const EXPIRES_AT_KEY = "eecs_session_expires_at";
const SESSION_REVISION_KEY = "eecs_session_revision";
const USER_KEY = "eecs_user";
const AUTH_EVENT = "eecs-auth-change";
const AUTH_CHANNEL = "eecs-auth-session";
const SESSION_NOTICE_KEY = "eecs_session_notice";

type SessionClearReason = "manual" | "expired";
type AuthChangeDetail = { reason?: SessionClearReason; message?: string };

let channel: BroadcastChannel | null | undefined;

function getAuthChannel(): BroadcastChannel | null {
  if (typeof window === "undefined" || typeof BroadcastChannel === "undefined") return null;
  if (channel === undefined) {
    channel = new BroadcastChannel(AUTH_CHANNEL);
  }
  return channel;
}

export function logSessionDiagnostic(event: string, detail?: string) {
  if (typeof window === "undefined") return;
  const suffix = detail ? `: ${detail}` : "";
  console.info(`[Ellenor auth] ${event}${suffix}`);
}

function emitAuthChange(detail: AuthChangeDetail = {}) {
  if (typeof window === "undefined") return;
  window.dispatchEvent(new CustomEvent<AuthChangeDetail>(AUTH_EVENT, { detail }));
  getAuthChannel()?.postMessage({ type: "session-changed", detail });
}

export function saveSession(auth: AuthToken) {
  if (typeof window === "undefined") return;
  const previousUser = getSessionUser();
  if (previousUser?.id !== auth.user.id) {
    clearCachedProjects();
    clearActiveProjectId();
  }
  window.localStorage.setItem(TOKEN_KEY, auth.access_token);
  if (auth.refresh_token) window.localStorage.setItem(REFRESH_TOKEN_KEY, auth.refresh_token);
  else window.localStorage.removeItem(REFRESH_TOKEN_KEY);
  const expiresAt = auth.expires_at ?? getTokenExpiry(auth.access_token);
  if (expiresAt) window.localStorage.setItem(EXPIRES_AT_KEY, String(expiresAt));
  else window.localStorage.removeItem(EXPIRES_AT_KEY);
  window.localStorage.setItem(USER_KEY, JSON.stringify(auth.user));
  window.localStorage.setItem(SESSION_REVISION_KEY, `${Date.now()}-${Math.random().toString(36).slice(2)}`);
  window.sessionStorage.removeItem(SESSION_NOTICE_KEY);
  emitAuthChange();
}

export function getAccessToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem(TOKEN_KEY);
}

export function getRefreshToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem(REFRESH_TOKEN_KEY);
}

function getTokenExpiry(token: string | null): number | null {
  if (!token) return null;
  try {
    const encodedPayload = token.split(".")[1];
    if (!encodedPayload) return null;
    const payload = JSON.parse(window.atob(encodedPayload.replace(/-/g, "+").replace(/_/g, "/"))) as { exp?: unknown };
    return typeof payload.exp === "number" ? payload.exp : null;
  } catch {
    return null;
  }
}

export function getSessionExpiresAt(): number | null {
  if (typeof window === "undefined") return null;
  const stored = Number(window.localStorage.getItem(EXPIRES_AT_KEY));
  return Number.isFinite(stored) && stored > 0 ? stored : getTokenExpiry(getAccessToken());
}

export function getSessionUser(): AuthUser | null {
  if (typeof window === "undefined") return null;
  if (!getAccessToken()) {
    window.localStorage.removeItem(USER_KEY);
    clearActiveProjectId();
    clearCachedProjects();
    return null;
  }
  const raw = window.localStorage.getItem(USER_KEY);
  if (!raw) return null;

  try {
    return JSON.parse(raw) as AuthUser;
  } catch {
    expireSession("Your saved session could not be read. Please sign in again.");
    return null;
  }
}

export function clearSession(reason: SessionClearReason = "manual", message?: string) {
  if (typeof window === "undefined") return;
  window.localStorage.removeItem(TOKEN_KEY);
  window.localStorage.removeItem(REFRESH_TOKEN_KEY);
  window.localStorage.removeItem(EXPIRES_AT_KEY);
  window.localStorage.removeItem(SESSION_REVISION_KEY);
  window.localStorage.removeItem(USER_KEY);
  if (reason === "expired" && message) {
    window.sessionStorage.setItem(SESSION_NOTICE_KEY, message);
  } else if (reason === "manual") {
    window.sessionStorage.removeItem(SESSION_NOTICE_KEY);
  }
  clearActiveProjectId();
  clearCachedProjects();
  logSessionDiagnostic(reason === "manual" ? "explicit_logout" : "session_invalidated", message);
  emitAuthChange({ reason, message });
}

export function expireSession(message = "Your session expired. Please sign in again.") {
  clearSession("expired", message);
}

export function consumeSessionNotice(): string {
  if (typeof window === "undefined") return "";
  const notice = window.sessionStorage.getItem(SESSION_NOTICE_KEY) ?? "";
  window.sessionStorage.removeItem(SESSION_NOTICE_KEY);
  return notice;
}

export function subscribeToAuthChanges(callback: (detail?: AuthChangeDetail) => void) {
  if (typeof window === "undefined") return () => undefined;
  const onAuthChange = (event: Event) => callback((event as CustomEvent<AuthChangeDetail>).detail);
  const onStorage = (event: StorageEvent) => {
    if (!event.key || [TOKEN_KEY, REFRESH_TOKEN_KEY, EXPIRES_AT_KEY, SESSION_REVISION_KEY, USER_KEY].includes(event.key)) callback();
  };
  const onChannelMessage = (event: MessageEvent<{ type?: string; detail?: AuthChangeDetail }>) => {
    if (event.data?.type === "session-changed") callback(event.data.detail);
  };
  window.addEventListener(AUTH_EVENT, onAuthChange);
  window.addEventListener("storage", onStorage);
  getAuthChannel()?.addEventListener("message", onChannelMessage);
  return () => {
    window.removeEventListener(AUTH_EVENT, onAuthChange);
    window.removeEventListener("storage", onStorage);
    getAuthChannel()?.removeEventListener("message", onChannelMessage);
  };
}
