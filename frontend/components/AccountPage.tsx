"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { apiDelete } from "../lib/api";
import { apiGet } from "../lib/api";
import { activeSubscription, customerStatusLabel, formatAmount, formatBillingInterval, formatDate, subscriptionLifecycleStatus } from "../lib/customer-display";
import { clearSession, getSessionUser } from "../lib/session";
import type { AuthMessage, AuthUser, BillingOverview } from "../lib/types";
import { StateBlock } from "./StateBlock";

export function AccountPage() {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [notice, setNotice] = useState("");
  const [processing, setProcessing] = useState(false);
  const [billing, setBilling] = useState<BillingOverview | null>(null);

  useEffect(() => {
    setUser(getSessionUser());
    void apiGet<BillingOverview>("/billing/subscription").then(setBilling).catch(() => setBilling(null));
  }, []);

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
      <article className="panel actionPanel">
        <div className="sectionHeader">
          <div>
            <p className="eyebrow">Subscription</p>
            <h2>{billing?.access_mode === "EARLY_ACCESS" || billing?.billing_mode === "disabled" ? "Early Access" : activeSubscription(billing?.subscriptions ?? [])?.package_name ?? "No active package"}</h2>
          </div>
          <Link className="ghostButton" href="/billing">Open billing</Link>
        </div>
        {activeSubscription(billing?.subscriptions ?? []) ? (
          <>
            <p className="statusLine">{customerStatusLabel(subscriptionLifecycleStatus(activeSubscription(billing?.subscriptions ?? []) ?? { status: "PENDING" }))}</p>
            <p>{formatAmount(activeSubscription(billing?.subscriptions ?? [])?.amount_minor ?? 0, activeSubscription(billing?.subscriptions ?? [])?.currency ?? "UGX")} / {formatBillingInterval(activeSubscription(billing?.subscriptions ?? [])?.billing_interval ?? "MONTHLY")}</p>
            <p className="helperText">{formatDate(activeSubscription(billing?.subscriptions ?? [])?.current_period_end)} is the current renewal or expiry date.</p>
          </>
        ) : billing?.access_mode === "EARLY_ACCESS" || billing?.billing_mode === "disabled" ? <p className="helperText">Paid subscriptions are currently disabled while Ellenor Events is in Early Access. No payment details or fabricated subscription period are shown.</p> : <p className="helperText">Choose a package to see subscription and payment details here.</p>}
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
