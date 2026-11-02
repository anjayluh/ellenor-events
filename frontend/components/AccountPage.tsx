"use client";

import { useEffect, useState } from "react";
import { apiDelete } from "../lib/api";
import { clearSession, getSessionUser } from "../lib/session";
import type { AuthMessage, AuthUser } from "../lib/types";
import { StateBlock } from "./StateBlock";

export function AccountPage() {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [notice, setNotice] = useState("");
  const [processing, setProcessing] = useState(false);

  useEffect(() => setUser(getSessionUser()), []);

  async function closeAccount() {
    if (processing || !window.confirm("Close this Ellenor Events account? Your event history will be preserved for record-keeping, but you will no longer be able to sign in.")) return;
    setProcessing(true);
    try {
      const result = await apiDelete<AuthMessage>("/auth/me");
      clearSession();
      setNotice(result.message);
      window.location.replace("/login");
    } catch (error) {
      setNotice(error instanceof Error ? error.message : "We could not close your account yet.");
      setProcessing(false);
    }
  }

  if (!user) return <StateBlock title="Sign in to manage your account" message="Your account details are private. Sign in to continue." action={{ href: "/login", label: "Sign in" }} />;

  return (
    <section className="stack">
      <article className="hero compact">
        <p className="eyebrow">Your account</p>
        <h1>Account details</h1>
        <p>Keep your sign-in details and Ellenor Events workspace access in one place.</p>
      </article>
      <article className="panel actionPanel">
        <p className="eyebrow">Profile</p>
        <h2>{user.name ?? "Ellenor Events account"}</h2>
        <p>{user.email ?? "Email not available"}</p>
        <p className="helperText">Account type: {(user.account_type ?? "EVENT_OWNER").replaceAll("_", " ").toLowerCase()} · Status: {(user.status ?? "ACTIVE").toLowerCase()}</p>
      </article>
      <article className="panel actionPanel dangerPanel">
        <p className="eyebrow">Close account</p>
        <h2>Leave Ellenor Events</h2>
        <p>Your event records are preserved, but access is closed and the account cannot be used to sign in again.</p>
        <button className="ghostButton danger" type="button" disabled={processing} onClick={() => void closeAccount()}>{processing ? "Closing account..." : "Close my account"}</button>
        {notice ? <p className="authMessage" role="status">{notice}</p> : null}
      </article>
    </section>
  );
}
