"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { apiGet, apiPost } from "../lib/api";
import { activeSubscription, customerStatusLabel, describeGrant, formatPrice, subscriptionIsWriteActive } from "../lib/customer-display";
import { getAccessToken, subscribeToAuthChanges } from "../lib/session";
import type { BillingOverview, CatalogPackage, CheckoutResponse, PackagePrice } from "../lib/types";
import { StateBlock } from "./StateBlock";

export function PackageCatalogPage() {
  const [packages, setPackages] = useState<CatalogPackage[]>([]);
  const [billing, setBilling] = useState<BillingOverview | null>(null);
  const [status, setStatus] = useState<"loading" | "ready" | "error">("loading");
  const [message, setMessage] = useState("");
  const [checkoutStatus, setCheckoutStatus] = useState<Record<string, string>>({});

  useEffect(() => {
    const loadCatalog = async () => {
      try {
        const nextPackages = await apiGet<CatalogPackage[]>("/catalog/packages");
        setPackages(nextPackages);
        const token = getAccessToken();
        if (token) {
          try {
            setBilling(await apiGet<BillingOverview>("/billing/subscription", token));
          } catch {
            setBilling(null);
          }
        } else {
          setBilling(null);
        }
        setStatus("ready");
      } catch (error) {
        setMessage(error instanceof Error ? error.message : "Could not load packages.");
        setStatus("error");
      }
    };

    void loadCatalog();
    return subscribeToAuthChanges(() => void loadCatalog());
  }, []);

  if (status === "loading") return <StateBlock title="Loading packages" message="Preparing Ellenor Events package options." />;
  if (status === "error") return <StateBlock title="Packages unavailable" message={message} />;
  if (!packages.length) return <StateBlock title="Packages coming soon" message="Ellenor Events packages are being prepared." />;

  const currentSubscription = activeSubscription(billing?.subscriptions ?? []);
  const billingEnabled = packages[0]?.billing_enabled ?? false;

  async function startCheckout(price: PackagePrice) {
    setCheckoutStatus((current) => ({ ...current, [price.id]: "Preparing checkout..." }));
    try {
      const renewalSubscription = currentSubscription && !subscriptionIsWriteActive(currentSubscription) ? currentSubscription : null;
      const endpoint = renewalSubscription ? "/billing/subscription/renew" : "/billing/checkout";
      const body = renewalSubscription
        ? { subscription_id: renewalSubscription.id, package_price_id: price.id }
        : { package_price_id: price.id };
      const response = await apiPost<CheckoutResponse, typeof body>(endpoint, body);
      setCheckoutStatus((current) => ({ ...current, [price.id]: "Redirecting to payment..." }));
      window.location.href = response.checkout_url;
    } catch (error) {
      setCheckoutStatus((current) => ({ ...current, [price.id]: error instanceof Error ? error.message : "Checkout is not available yet." }));
    }
  }

  const activePackagePriceId = currentSubscription && subscriptionIsWriteActive(currentSubscription) ? currentSubscription.package_price_id : null;
  const activePackagePlanId = currentSubscription && subscriptionIsWriteActive(currentSubscription) ? currentSubscription.package_plan_id : null;
  const isAuthenticated = Boolean(getAccessToken());

  return (
    <section className="stack">
      <section className="hero compact">
        <p className="eyebrow">Packages</p>
        <h1>Choose the planning support that fits your event.</h1>
        <p>Packages define the event capacity and planning tools available to your Ellenor Events account. {billingEnabled ? "Checkout always uses the package price selected from the backend catalog." : "Paid subscriptions are being prepared while Early Access is open, so you can explore the options without checkout."}</p>
      </section>
      {!billingEnabled ? <article className="panel attentionPanel" role="status"><p className="eyebrow">Early Access</p><h2>Use Ellenor Events while subscriptions are being prepared.</h2><p>You do not need to choose a package or enter payment details right now. Your event workspace will remain subject to the normal account and event permissions.</p></article> : null}
      <section className="grid threeColumns">
        {packages.map((catalogPackage) => (
          <article className="panel resourceCard" key={catalogPackage.id}>
            <p className="eyebrow">{catalogPackage.is_add_on ? "Add-on" : "Package"}</p>
            <div className="cardTitleRow">
              <h2>{catalogPackage.name}</h2>
              {activePackagePlanId === catalogPackage.id ? <span className="badge successBadge">Current package</span> : null}
            </div>
            <p>{catalogPackage.description}</p>
            <div className="meta">
              {!billingEnabled ? <span className="badge">Details available when billing opens</span> : catalogPackage.prices.length ? catalogPackage.prices.map((price) => <span className="badge" key={price.id}>{formatPrice(price)}</span>) : <span className="badge">Pricing to be confirmed</span>}
            </div>
            <ul>
              {catalogPackage.entitlement_grants.map((grant) => <li key={grant.id}>{describeGrant(grant)}</li>)}
            </ul>
            <div className="buttonRow compactButtons">
              {!billingEnabled ? <span className="badge">Available during Early Access</span> : !isAuthenticated && catalogPackage.prices.length ? (
                <Link className="primaryButton" href="/login">Sign in to choose</Link>
              ) : catalogPackage.prices.length ? catalogPackage.prices.map((price) => (
                <button className={activePackagePriceId === price.id ? "ghostButton" : "primaryButton"} data-icon={activePackagePriceId === price.id ? "✓" : "→"} disabled={activePackagePriceId === price.id || checkoutStatus[price.id] === "Preparing checkout..." || checkoutStatus[price.id] === "Redirecting to payment..."} key={price.id} type="button" onClick={() => void startCheckout(price)}>
                  {activePackagePriceId === price.id ? "Current package" : checkoutStatus[price.id] === "Preparing checkout..." ? "Preparing..." : currentSubscription && !subscriptionIsWriteActive(currentSubscription) ? "Renew with this package" : "Choose package"}
                </button>
              )) : <button className="ghostButton" disabled type="button">Checkout coming soon</button>}
            </div>
            {catalogPackage.prices.map((price) => checkoutStatus[price.id] ? <p className="helperText" key={`${price.id}-status`}>{checkoutStatus[price.id]}</p> : null)}
            {currentSubscription && activePackagePlanId === catalogPackage.id ? <p className="helperText">Your current access is {customerStatusLabel(currentSubscription.lifecycle_status ?? currentSubscription.status)}.</p> : null}
          </article>
        ))}
      </section>
    </section>
  );
}
