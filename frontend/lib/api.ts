import { expireSession, getAccessToken, getRefreshToken, getSessionExpiresAt, logSessionDiagnostic, saveSession, subscribeToAuthChanges } from "./session";
import type { AuthToken } from "./types";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL;

function defaultApiBaseUrl() {
  if (typeof window !== "undefined" && ["localhost", "127.0.0.1"].includes(window.location.hostname)) {
    return "http://127.0.0.1:8000";
  }
  return "";
}

function apiUrl(path: string) {
  const baseUrl = API_BASE_URL ?? defaultApiBaseUrl();
  return `${baseUrl}${path}`;
}

function browserOriginHeader(): Record<string, string> {
  if (typeof window === "undefined") return {};
  return { "X-Ellenor-Frontend-Origin": window.location.origin };
}

export class ApiError extends Error {
  constructor(public status: number, message: string, public sessionExpired = false) {
    super(message);
  }
}

function userFacingMessage(status: number, detail: unknown): string {
  const raw = typeof detail === "string" ? detail : typeof detail === "object" && detail !== null && "message" in detail && typeof detail.message === "string" ? detail.message : "";
  const normalized = raw.toLowerCase();
  if (normalized.includes("invalid email or password") || normalized.includes("invalid credentials")) return "The email or password does not match. Please try again.";
  if (normalized.includes("already confirmed") || normalized.includes("already verified") || normalized.includes("confirmed ellenor events account") || normalized.includes("confirmed account")) return "Your email is already confirmed. Please sign in instead.";
  if (normalized.includes("already registered") || (normalized.includes("already exists") && normalized.includes("email"))) {
    return "An account already exists with this email. Choose Sign in instead. If you have not confirmed it yet, check your email for the confirmation link first.";
  }
  if (normalized.includes("supabase auth rejected account creation")) {
    return "We could not create your account yet. Check your details and try again. If you already used this email, choose Sign in or Reset password instead.";
  }
  if (normalized.includes("email confirmation could not be completed")) {
    return "We could not finish creating your account because the confirmation email service is temporarily unavailable. Please try again in a few minutes.";
  }
  if (normalized.includes("password reset emails are temporarily unavailable")) {
    return "Password reset emails are temporarily unavailable. Please try again in a few minutes. If the email still does not arrive, contact Ellenor Events support.";
  }
  if (normalized === "private document storage is not configured") {
    return "File storage hasn’t been set up yet. No file was saved. Contact Ellenor Events support.";
  }
  if (normalized === "document storage is unavailable" || normalized === "document upload was not accepted by storage") {
    return "We couldn’t save your file right now. Try uploading it again in a few minutes.";
  }
  if (normalized.includes("checkout is not configured") || normalized.includes("payment service is not configured")) {
    return "Checkout is not available yet because payment service setup is incomplete. Your account has not been charged. Please contact Ellenor Events support.";
  }
  if (normalized.includes("checkout is unavailable") || normalized.includes("payment service is temporarily unavailable")) {
    return "We could not start checkout because the payment service is temporarily unavailable. Your account has not been charged. Please try again later.";
  }
  if (normalized.includes("rejected checkout creation") || normalized.includes("rejected the request")) {
    return "We could not start checkout because the payment service rejected the request. Your account has not been charged. Please try again later.";
  }
  if (normalized.includes("payment is already in progress")) {
    return "A payment is already in progress for this package. Return to Billing to resume it or wait for confirmation before trying again.";
  }
  if (normalized.includes("not confirmed") || normalized.includes("email address is not confirmed") || normalized.includes("confirm the email")) {
    return "Your account is not confirmed yet. Check the email address you signed up with for the confirmation link, then return here to sign in.";
  }
  if (normalized.includes("suspended")) return "This account is currently paused. Please contact Ellenor Events support for help.";
  if (normalized.includes("no longer active") || normalized.includes("account is not active")) return "This Ellenor Events account is no longer active.";
  if (status === 401 || normalized.includes("bearer token") || normalized.includes("invalid bearer")) return "Please sign in to continue.";
  if (status === 403 && (normalized.includes("admin") || normalized.includes("staff"))) return "This area is available to Ellenor Events team members only.";
  if (normalized.includes("not a member") || normalized.includes("not available to this account")) return "You do not have access to this event.";
  if (normalized.includes("insufficient") || normalized.includes("permission")) return "You do not have permission to do that.";
  if (status >= 500) return "Something went wrong on our side. Please try again in a moment.";
  return raw || `We could not complete that request (${status}).`;
}

function isPublicPath(path: string) {
  if (/^\/vendors\/marketplace(?:\/[^/?]+(?:\/portfolio)?)?(?:\?.*)?$/.test(path)) return true;
  return path.startsWith("/auth/") || path.startsWith("/catalog/") || path === "/invites/accept" || /^\/invites\/[^/]+$/.test(path) || /^\/guest-invites\/[^/]+$/.test(path) || /^\/guest-invites\/[^/]+\/respond$/.test(path) || /^\/guest-rsvps\/[^/]+(?:\/(?:functions\/[^/]+\/)?respond)?$/.test(path);
}

function resolveAccessToken(path: string, token?: string): string | null {
  if (isPublicPath(path)) return null;
  return token ?? getAccessToken();
}

async function requestRaw(path: string, options: RequestInit = {}, token?: string): Promise<Response> {
  const accessToken = resolveAccessToken(path, token);
  const headers = new Headers(options.headers);
  Object.entries(browserOriginHeader()).forEach(([key, value]) => headers.set(key, value));
  if (accessToken) headers.set("Authorization", `Bearer ${accessToken}`);
  try {
    return await fetch(apiUrl(path), { ...options, headers });
  } catch {
    throw new ApiError(0, "Unable to connect. Check your internet connection and try again.");
  }
}

type RefreshResult = "refreshed" | "invalid" | "unavailable" | "not_available";

let refreshPromise: Promise<RefreshResult> | null = null;
let lifecycleCleanup: (() => void) | null = null;
const REFRESH_LOCK_KEY = "eecs_refresh_lock";
const REFRESH_LOCK_TTL_MS = 15000;
const REFRESH_WAIT_MS = 8000;
const REFRESH_LEAD_SECONDS = 300;

function tabId(): string {
  if (typeof window === "undefined") return "server";
  const key = "eecs_auth_tab_id";
  const existing = window.sessionStorage.getItem(key);
  if (existing) return existing;
  const id = `${Date.now()}-${Math.random().toString(36).slice(2)}`;
  window.sessionStorage.setItem(key, id);
  return id;
}

function sessionWasRotated(accessToken: string | null, refreshToken: string): boolean {
  return getRefreshToken() !== refreshToken || (accessToken !== null && getAccessToken() !== accessToken);
}

function acquireRefreshLock(): boolean {
  if (typeof window === "undefined") return true;
  const now = Date.now();
  const owner = tabId();
  const current = window.localStorage.getItem(REFRESH_LOCK_KEY);
  if (current) {
    try {
      const lock = JSON.parse(current) as { owner?: string; acquiredAt?: number };
      if (lock.owner !== owner && typeof lock.acquiredAt === "number" && now - lock.acquiredAt < REFRESH_LOCK_TTL_MS) return false;
    } catch {
      // Replace an unreadable lock.
    }
  }
  window.localStorage.setItem(REFRESH_LOCK_KEY, JSON.stringify({ owner, acquiredAt: now }));
  try {
    return (JSON.parse(window.localStorage.getItem(REFRESH_LOCK_KEY) ?? "{}").owner) === owner;
  } catch {
    return false;
  }
}

function releaseRefreshLock() {
  if (typeof window === "undefined") return;
  try {
    const lock = JSON.parse(window.localStorage.getItem(REFRESH_LOCK_KEY) ?? "{}") as { owner?: string };
    if (lock.owner === tabId()) window.localStorage.removeItem(REFRESH_LOCK_KEY);
  } catch {
    window.localStorage.removeItem(REFRESH_LOCK_KEY);
  }
}

async function waitForOtherTab(accessToken: string | null, refreshToken: string): Promise<RefreshResult> {
  if (sessionWasRotated(accessToken, refreshToken)) return "refreshed";
  await new Promise<void>((resolve) => {
    let settled = false;
    const finish = () => {
      if (settled) return;
      settled = true;
      window.clearTimeout(timeout);
      unsubscribe();
      resolve();
    };
    const unsubscribe = subscribeToAuthChanges(finish);
    const timeout = window.setTimeout(finish, REFRESH_WAIT_MS);
  });
  return sessionWasRotated(accessToken, refreshToken) ? "refreshed" : "unavailable";
}

async function refreshAccessToken(expectedAccessToken = getAccessToken(), expectedRefreshToken = getRefreshToken()): Promise<RefreshResult> {
  if (!expectedRefreshToken) return "not_available";
  if (sessionWasRotated(expectedAccessToken, expectedRefreshToken)) return "refreshed";
  if (!acquireRefreshLock()) {
    logSessionDiagnostic("refresh_waiting", "another tab is refreshing the session");
    return waitForOtherTab(expectedAccessToken, expectedRefreshToken);
  }
  const refreshToken = getRefreshToken();
  if (!refreshToken) {
    releaseRefreshLock();
    return "not_available";
  }
  if (!refreshPromise) {
    refreshPromise = (async () => {
      try {
        if (sessionWasRotated(expectedAccessToken, expectedRefreshToken)) return "refreshed";
        logSessionDiagnostic("refresh_started");
        const response = await fetch(apiUrl("/auth/refresh"), {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ refresh_token: refreshToken })
        });
        if (response.status === 401 || response.status === 400) {
          if (sessionWasRotated(expectedAccessToken, expectedRefreshToken)) return "refreshed";
          logSessionDiagnostic("refresh_failed", "provider rejected the refresh token");
          expireSession("Your sign-in session has ended. Please sign in again.");
          return "invalid";
        }
        if (!response.ok) {
          logSessionDiagnostic("refresh_failed", "provider temporarily unavailable");
          return "unavailable";
        }
        const refreshed = await response.json() as AuthToken;
        if (!refreshed.access_token || !refreshed.refresh_token) {
          logSessionDiagnostic("refresh_failed", "provider returned an incomplete session");
          return "unavailable";
        }
        saveSession(refreshed);
        logSessionDiagnostic("refresh_succeeded");
        return "refreshed";
      } catch {
        logSessionDiagnostic("refresh_failed", "network or parsing error");
        return "unavailable";
      } finally {
        refreshPromise = null;
        releaseRefreshLock();
      }
    })();
  }
  return refreshPromise;
}

async function requestWithRefresh(path: string, options: RequestInit = {}, token?: string): Promise<{ response: Response; expireOnUnauthorized: boolean }> {
  const accessToken = resolveAccessToken(path, token);
  const refreshToken = getRefreshToken();
  const response = await requestRaw(path, options, token);
  if (response.status !== 401 || !accessToken || isPublicPath(path)) {
    return { response, expireOnUnauthorized: true };
  }
  logSessionDiagnostic("recovery_triggered", "authenticated request returned 401");
  const refreshResult = await refreshAccessToken(accessToken, refreshToken);
  if (refreshResult === "refreshed") {
    return { response: await requestRaw(path, options, getAccessToken() ?? undefined), expireOnUnauthorized: true };
  }
  return { response, expireOnUnauthorized: refreshResult !== "unavailable" };
}

export function startSessionLifecycle(): () => void {
  if (typeof window === "undefined" || lifecycleCleanup) return lifecycleCleanup ?? (() => undefined);

  const refreshIfNeeded = (trigger: string) => {
    const refreshToken = getRefreshToken();
    const expiresAt = getSessionExpiresAt();
    if (!refreshToken || !expiresAt) return;
    const secondsRemaining = expiresAt - Math.floor(Date.now() / 1000);
    if (secondsRemaining > REFRESH_LEAD_SECONDS) return;
    logSessionDiagnostic("access_token_nearing_expiry", trigger);
    void refreshAccessToken().then((result) => {
      if (result === "invalid") logSessionDiagnostic("session_invalidated", "refresh token is no longer valid");
    });
  };

  if (getAccessToken() || getRefreshToken()) logSessionDiagnostic("session_restored");
  const interval = window.setInterval(() => refreshIfNeeded("background timer"), 60000);
  const onVisibilityChange = () => {
    if (document.visibilityState === "visible") refreshIfNeeded("tab became visible");
  };
  const onPageShow = () => refreshIfNeeded("page restored");
  const onOnline = () => refreshIfNeeded("network restored");
  document.addEventListener("visibilitychange", onVisibilityChange);
  window.addEventListener("pageshow", onPageShow);
  window.addEventListener("online", onOnline);
  refreshIfNeeded("initial session check");

  lifecycleCleanup = () => {
    window.clearInterval(interval);
    document.removeEventListener("visibilitychange", onVisibilityChange);
    window.removeEventListener("pageshow", onPageShow);
    window.removeEventListener("online", onOnline);
    lifecycleCleanup = null;
  };
  return lifecycleCleanup;
}

async function parseResponse<T>(response: Response, hadAuth: boolean, expireOnUnauthorized = true): Promise<T> {
  if (!response.ok) {
    let message = response.status === 401 ? "Please sign in to continue." : `We could not complete that request (${response.status}).`;
    let detail: unknown = "";
    try {
      const payload = await response.json();
      detail = payload.detail;
      message = userFacingMessage(response.status, detail);
    } catch {
      // Keep default message when the response is not JSON.
    }
    if (response.status === 401 && hadAuth && expireOnUnauthorized) {
      const sessionMessage = "Your sign-in session has ended. Please sign in again.";
      expireSession(sessionMessage);
      throw new ApiError(response.status, sessionMessage, true);
    }
    throw new ApiError(response.status, message);
  }

  return response.json() as Promise<T>;
}

export async function apiGet<T>(path: string, token?: string): Promise<T> {
  const accessToken = resolveAccessToken(path, token);
  const result = await requestWithRefresh(path, { cache: "no-store" }, token);
  return parseResponse<T>(result.response, Boolean(accessToken), result.expireOnUnauthorized);
}

export async function apiPost<TResponse, TPayload>(path: string, payload: TPayload, token?: string): Promise<TResponse> {
  const accessToken = resolveAccessToken(path, token);
  const result = await requestWithRefresh(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload)
  }, token);
  return parseResponse<TResponse>(result.response, Boolean(accessToken), result.expireOnUnauthorized);
}

export async function apiPut<TResponse, TPayload>(path: string, payload: TPayload, token?: string): Promise<TResponse> {
  const accessToken = resolveAccessToken(path, token);
  const result = await requestWithRefresh(path, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload)
  }, token);
  return parseResponse<TResponse>(result.response, Boolean(accessToken), result.expireOnUnauthorized);
}

export async function apiPatch<TResponse, TPayload>(path: string, payload: TPayload, token?: string): Promise<TResponse> {
  const accessToken = resolveAccessToken(path, token);
  const result = await requestWithRefresh(path, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload)
  }, token);
  return parseResponse<TResponse>(result.response, Boolean(accessToken), result.expireOnUnauthorized);
}

export async function apiDelete<TResponse>(path: string, token?: string): Promise<TResponse> {
  const accessToken = resolveAccessToken(path, token);
  const result = await requestWithRefresh(path, { method: "DELETE" }, token);
  return parseResponse<TResponse>(result.response, Boolean(accessToken), result.expireOnUnauthorized);
}

export async function apiUpload<TResponse>(path: string, formData: FormData, token?: string): Promise<TResponse> {
  const accessToken = resolveAccessToken(path, token);
  const result = await requestWithRefresh(path, {
    method: "POST",
    body: formData
  }, token);
  return parseResponse<TResponse>(result.response, Boolean(accessToken), result.expireOnUnauthorized);
}

export async function apiDownload(path: string, token?: string): Promise<{ blob: Blob; filename: string | null }> {
  const accessToken = resolveAccessToken(path, token);
  const result = await requestWithRefresh(path, { cache: "no-store" }, token);
  if (!result.response.ok) {
    await parseResponse<never>(result.response, Boolean(accessToken), result.expireOnUnauthorized);
  }
  const disposition = result.response.headers.get("Content-Disposition");
  const filename = disposition?.match(/filename="?([^";]+)"?/i)?.[1] ?? null;
  return { blob: await result.response.blob(), filename };
}
