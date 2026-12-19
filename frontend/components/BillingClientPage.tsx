"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { apiGet } from "../lib/api";
import { activeSubscription, customerStatusLabel, entitlementName, formatAmount, formatBillingInterval, formatDate, sortEntitlementKeys, subscriptionEntitlementQuantity, subscriptionIsWriteActive, subscriptionLifecycleStatus } from "../lib/customer-display";
import type { BillingOverview, CheckoutStatus } from "../lib/types";
import { StateBlock } from "./StateBlock";

export function BillingClientPage() {
  const searchParams = useSearchParams();
  const provider = searchParams.get("provider");
  const reference = searchParams.get("reference");
  const [overview, setOverview] = useState<BillingOverview | null>(null);
  const [status, setStatus] = useState<"loading" | "ready" | "error">("loading");
  const [message, setMessage] = useState("");
  const [checkoutStatus, setCheckoutStatus] = useState<CheckoutStatus | null>(null);

  useEffect(() => {
    let cancelled = false;
    let attempts = 0;

    const load = async () => {
      try {
        const nextOverview = await apiGet<BillingOverview>("/billing/subscription");
        if (cancelled) return;
        setOverview(nextOverview);
        if (provider && reference) {
          const nextStatus = await apiGet<CheckoutStatus>(`/billing/checkout/status?provider=${encodeURIComponent(provider)}&reference=${encodeURIComponent(reference)}`);
          if (cancelled) return;
          setCheckoutStatus(nextStatus);
        }
        setStatus("ready");
      } catch (error) {
        if (cancelled) return;
        setMessage(error instanceof Error ? error.message : "Could not load billing.");
        setStatus("error");
      }
    };

    void load();
    const retryTimer: number | undefined = provider && reference ? window.setInterval(() => {
      attempts += 1;
      if (attempts > 6 || checkoutStatus?.verified || ["FAILED", "CANCELLED", "REFUNDED"].includes(checkoutStatus?.payment_status ?? "")) {
        window.clearInterval(retryTimer);
        return;
      }
      void load();
    }, 4000) : undefined;
    return () => {
      cancelled = true;
      if (retryTimer !== undefined) window.clearInterval(retryTimer);
    };
  }, [checkoutStatus?.payment_status, checkoutStatus?.verified, provider, reference]);

  if (status === "loading") return <StateBlock title="Loading billing" message="Preparing your Ellenor Events billing status." />;
  if (status === "error") return <StateBlock title="Billing unavailable" message={message} action={message.toLowerCase().includes("sign in") ? { href: "/login", label: "Sign in" } : undefined} />;
  if (!overview || !overview.subscriptions.length) return (
    <section className="stack">
      {overview?.access_mode === "EARLY_ACCESS" || overview?.billing_mode === "disabled" ? <article className="panel successPanel" role="status"><p className="eyebrow">Early Access</p><h2>Your planning workspace is available.</h2><p>Paid subscriptions are currently disabled while Ellenor Events is in Early Access. You do not need payment details, and no paid subscription has been created for this access.</p><p className="helperText">Your account, event data, permissions and planning tools remain separate from future billing.</p></article> : null}
      {checkoutStatus ? <article className={`panel paymentReturn ${checkoutStatus.verified ? "successPanel" : checkoutStatus.payment_status === "FAILED" || checkoutStatus.payment_status === "CANCELLED" ? "dangerPanel" : "attentionPanel"}`} role="status">
        <p className="eyebrow">Payment update</p>
        <h2>{checkoutStatus.verified ? "Your package is active" : checkoutStatus.payment_status === "FAILED" || checkoutStatus.payment_status === "CANCELLED" ? "Payment not completed" : "Payment verification in progress"}</h2>
        <p>{checkoutStatus.message}</p>
      </article> : null}
      {overview?.billing_mode !== "disabled" ? <StateBlock title="No active package yet" message="Choose a package to activate event access for your customer account." action={{ href: "/packages", label: "View packages" }} /> : null}
    </section>
  );

  const currentSubscription = activeSubscription(overview.subscriptions);
  const visibleEntitlements = sortEntitlementKeys(currentSubscription?.entitlement_summary ?? []);

  return (
    <section className="stack">
      {checkoutStatus ? <article className={`panel paymentReturn ${checkoutStatus.verified ? "successPanel" : checkoutStatus.payment_status === "FAILED" || checkoutStatus.payment_status === "CANCELLED" ? "dangerPanel" : "attentionPanel"}`} role="status">
        <p className="eyebrow">Payment update</p>
        <h2>{checkoutStatus.verified ? "Your package is active" : checkoutStatus.payment_status === "FAILED" || checkoutStatus.payment_status === "CANCELLED" ? "Payment not completed" : "Payment verification in progress"}</h2>
        <p>{checkoutStatus.message}</p>
        {!checkoutStatus.verified && checkoutStatus.payment_status !== "FAILED" && checkoutStatus.payment_status !== "CANCELLED" ? <p className="helperText">We will not grant paid access until the provider confirms the payment. You can safely refresh this page.</p> : null}
        {checkoutStatus.verified ? <Link className="primaryButton" href="/">Continue to your dashboard</Link> : null}
      </article> : null}
      <section className="hero compact">
        <p className="eyebrow">Billing</p>
        <h1>Your Ellenor Events access</h1>
        <p>Review your current package, access source, renewal or expiry date, and recent payment attempts.</p>
      </section>
      <section className="grid twoColumns">
        <article className="panel dashboardCard">
          <p className="eyebrow">Current Subscription</p>
          <h2>{currentSubscription?.package_name ?? "Ellenor Events package"}</h2>
          {currentSubscription ? (
            <>
              <p className="statusLine">Status: <strong>{customerStatusLabel(subscriptionLifecycleStatus(currentSubscription))}</strong></p>
              <p>{formatAmount(currentSubscription.amount_minor, currentSubscription.currency)} / {formatBillingInterval(currentSubscription.billing_interval)}</p>
              <p>Started: {formatDate(currentSubscription.started_at ?? currentSubscription.current_period_start)}</p>
              <p>{currentSubscription.current_period_end ? `Renews or expires on ${formatDate(currentSubscription.current_period_end)}` : "Renewal or expiry date is not set yet."}</p>
              {currentSubscription.lifecycle_status === "EXPIRED" || currentSubscription.status === "EXPIRED" ? <p className="helperText">Your event data remains available in read-only mode. Renew your package to make changes again.</p> : null}
              <p className="helperText">
                {currentSubscription.access_source === "MARKETING" ? "This access was granted through an Ellenor Events promotion." : "This access is connected to your selected package."}
                {currentSubscription.cancel_at_period_end ? " It is set to end at the current period close." : ""}
              </p>
              {!subscriptionIsWriteActive(currentSubscription) ? <Link className="primaryButton" href="/packages">Renew subscription</Link> : null}
            </>
          ) : (
            <p className="helperText">Choose an active package to see subscription details.</p>
          )}
        </article>

        <article className="panel dashboardCard">
          <p className="eyebrow">Entitlements</p>
          <h2>What your account can use</h2>
          {visibleEntitlements.length ? (
            <div className="usageList">
              {visibleEntitlements.map((entitlement, index) => (
                <div className="usageRow" key={`${String(entitlement.key)}-${index}`}>
                  <span>{entitlementName(String(entitlement.key))}</span>
                  <strong>{subscriptionEntitlementQuantity(entitlement)}</strong>
                </div>
              ))}
            </div>
          ) : (
            <p className="helperText">No active entitlement summary is available for this package yet.</p>
          )}
        </article>

        <article className="panel tablePanel">
          <p className="eyebrow">Other Access Records</p>
          <h2>Subscription history</h2>
          <div className="tableScroller">
            <table className="dataTable">
              <thead><tr><th>Package</th><th>Status</th><th>Amount</th><th>Period</th></tr></thead>
              <tbody>{overview.subscriptions.map((subscription) => (
                <tr key={subscription.id}>
                  <td>{subscription.package_name ?? "Ellenor Events package"}<small>{subscription.access_source === "MARKETING" ? "Promotional access" : "Package access"}</small></td>
                  <td>{customerStatusLabel(subscriptionLifecycleStatus(subscription))}</td>
                  <td>{formatAmount(subscription.amount_minor, subscription.currency)}</td>
                  <td>{subscription.current_period_end ? formatDate(subscription.current_period_end) : "Not set"}</td>
                </tr>
              ))}</tbody>
            </table>
          </div>
        </article>

        <section className="panel tablePanel">
          <p className="eyebrow">Payments</p>
          <h2>Recent payment attempts</h2>
          {overview.payments.length ? (
            <div className="tableScroller">
              <table className="dataTable">
                <thead><tr><th>Date</th><th>Amount</th><th>Status</th><th>Reference</th></tr></thead>
                <tbody>{overview.payments.map((payment) => (
                  <tr key={payment.id}>
                    <td>{formatDate(payment.created_at)}<small>{new Date(payment.created_at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}</small></td>
                    <td>{formatAmount(payment.amount_minor, payment.currency)}</td>
                    <td>{customerStatusLabel(payment.status)}</td>
                    <td>{payment.provider}<small>{payment.provider_reference}</small></td>
                  </tr>
                ))}</tbody>
              </table>
            </div>
          ) : (
            <StateBlock title="No payment attempts yet" message="Payment history will appear here after checkout begins." />
          )}
        </section>
        {overview.reminders.length ? (
          <section className="panel dashboardCard">
            <p className="eyebrow">Subscription reminders</p>
            <h2>Keep your planning access active</h2>
            <p className="helperText">Your subscription needs attention. Renew before access becomes read-only.</p>
            <Link className="ghostButton" href="/packages">Review packages</Link>
          </section>
        ) : null}
      </section>
    </section>
  );
}
