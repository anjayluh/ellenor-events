import { expireSession, getAccessToken, getRefreshToken, saveSession } from "./session";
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
  if (status === 409 || normalized.includes("already registered") || normalized.includes("already exists")) {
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
  return path.startsWith("/auth/") || path.startsWith("/catalog/") || path === "/invites/accept" || /^\/invites\/[^/]+$/.test(path) || /^\/guest-invites\/[^/]+$/.test(path) || /^\/guest-invites\/[^/]+\/respond$/.test(path) || /^\/guest-rsvps\/[^/]+$/.test(path) || /^\/guest-rsvps\/[^/]+\/respond$/.test(path);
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

async function refreshAccessToken(): Promise<RefreshResult> {
  const refreshToken = getRefreshToken();
  if (!refreshToken) return "not_available";
  if (!refreshPromise) {
    refreshPromise = (async () => {
      try {
        const response = await fetch(apiUrl("/auth/refresh"), {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ refresh_token: refreshToken })
        });
        if (response.status === 401 || response.status === 400) {
          expireSession("Your sign-in session has ended. Please sign in again.");
          return "invalid";
        }
        if (!response.ok) return "unavailable";
        const refreshed = await response.json() as AuthToken;
        if (!refreshed.access_token || !refreshed.refresh_token) return "unavailable";
        saveSession(refreshed);
        return "refreshed";
      } catch {
        return "unavailable";
      } finally {
        refreshPromise = null;
      }
    })();
  }
  return refreshPromise;
}

async function requestWithRefresh(path: string, options: RequestInit = {}, token?: string): Promise<{ response: Response; expireOnUnauthorized: boolean }> {
  const accessToken = resolveAccessToken(path, token);
  const response = await requestRaw(path, options, token);
  if (response.status !== 401 || !accessToken || isPublicPath(path)) {
    return { response, expireOnUnauthorized: true };
  }
  const refreshResult = await refreshAccessToken();
  if (refreshResult === "refreshed") {
    return { response: await requestRaw(path, options, getAccessToken() ?? undefined), expireOnUnauthorized: true };
  }
  return { response, expireOnUnauthorized: refreshResult !== "unavailable" };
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
