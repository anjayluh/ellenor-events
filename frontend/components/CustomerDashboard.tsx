"use client";

import Link from "next/link";
import Image from "next/image";
import { useCallback, useEffect, useMemo, useState } from "react";
import { ApiError, apiGet } from "../lib/api";
import { setActiveProjectId } from "../lib/active-project";
import { activeSubscription, customerStatusLabel, entitlementName, entitlementQuantity, formatAmount, formatBillingInterval, formatDate, sortEntitlementKeys, subscriptionIsWriteActive, subscriptionLifecycleStatus } from "../lib/customer-display";
import { cacheProjects } from "../lib/project-cache";
import { getAccessToken, getSessionUser, subscribeToAuthChanges } from "../lib/session";
import type { AccountEntitlement, BillingOverview, CustomerAccountOverview, CustomerSubscription, Project } from "../lib/types";
import { EventCard } from "./EventCard";
import { ProjectOnboardingForm } from "./ProjectOnboardingForm";
import { StateBlock } from "./StateBlock";

type DashboardData = {
  accounts: CustomerAccountOverview[];
  billing: BillingOverview;
  projects: Project[];
};

function activeAccount(accounts: CustomerAccountOverview[]) {
  return accounts.find((account) => account.membership.status === "ACTIVE") ?? accounts[0] ?? null;
}

function visibleEntitlements(entitlements: AccountEntitlement[]) {
  return sortEntitlementKeys(entitlements).filter((entitlement) => {
    if (entitlement.status !== "ACTIVE") return false;
    return ["events", "guests_per_event", "collaborators_per_event", "committee_members_per_event", "vendors_per_event", "invitation_emails_per_month"].includes(entitlement.key);
  });
}

function subscriptionTone(subscription: CustomerSubscription | null) {
  if (!subscription) return "attention";
  const lifecycle = subscriptionLifecycleStatus(subscription);
  if (lifecycle === "ACTIVE" || lifecycle === "EXPIRING_SOON") return "success";
  if (["INCOMPLETE", "PAST_DUE", "FAILED"].includes(lifecycle)) return "attention";
  return "muted";
}

export function CustomerDashboard() {
  const [data, setData] = useState<DashboardData | null>(null);
  const [status, setStatus] = useState<"anonymous" | "loading" | "ready" | "error">("loading");
  const [message, setMessage] = useState("");
  const user = getSessionUser();

  const loadDashboard = useCallback(async () => {
    const token = getAccessToken();
    if (!token) {
      setData(null);
      setStatus("anonymous");
      return;
    }

    setStatus("loading");
    try {
      const [accounts, billing, projects] = await Promise.all([
        apiGet<CustomerAccountOverview[]>("/customer-accounts", token),
        apiGet<BillingOverview>("/billing/subscription", token),
        apiGet<Project[]>("/projects", token)
      ]);
      cacheProjects(projects);
      setData({ accounts, billing, projects });
      setStatus("ready");
    } catch (error) {
      if (error instanceof ApiError && error.status === 401) {
        setData(null);
        setStatus("anonymous");
        return;
      }
      setMessage(error instanceof Error ? error.message : "Could not load your Ellenor Events dashboard.");
      setStatus("error");
    }
  }, []);

  useEffect(() => {
    void loadDashboard();
    return subscribeToAuthChanges(() => void loadDashboard());
  }, [loadDashboard]);

  const account = useMemo(() => activeAccount(data?.accounts ?? []), [data?.accounts]);
  const subscription = activeSubscription(data?.billing.subscriptions ?? []);
  const eventsEntitlement = account?.entitlements.find((entitlement) => entitlement.key === "events" && entitlement.status === "ACTIVE") ?? null;
  const entitlementHighlights = visibleEntitlements(account?.entitlements ?? []);
  const activeEventCount = data?.projects.filter((project) => project.status !== "archived").length ?? 0;
  const isEarlyAccess = data?.billing.access_mode === "EARLY_ACCESS" || data?.billing.billing_mode === "disabled";
  const tone = subscriptionTone(subscription);

  if (status === "anonymous") {
    return (
      <>
        <section className="weddingHero">
          <div className="weddingHeroCopy">
            <p className="eyebrow">Ellenor Events · Made for celebrations in Uganda</p>
            <h1>Your online wedding planning assistant</h1>
            <p>Bring your guest list, invitations, RSVPs, budget, checklist and vendors together in one place.</p>
            <div className="buttonRow">
              <Link className="primaryButton" href="/register">Start planning your wedding</Link>
              <Link className="secondaryButton" href="/login">Sign in</Link>
            </div>
          </div>
          <Image className="weddingHeroArt" src="/assets/wedding-planning-illustration.svg" width={480} height={400} alt="Illustration of a Ugandan couple preparing for their wedding together" priority />
          <a className="weddingExplore" href="#how-it-works">Explore how it works <span aria-hidden="true">↓</span></a>
        </section>
        <section className="weddingInfo" id="how-it-works">
          <h2>How it works</h2>
          <ol className="weddingDetails">
            <li><h3>Create your event</h3><p>Set up a space for your wedding, introduction or reception.</p></li>
            <li><h3>Organise the details</h3><p>Add guests, set a budget and turn decisions into a checklist.</p></li>
            <li><h3>Plan together</h3><p>Invite your partner or committee and keep everyone working from the same plan.</p></li>
          </ol>
        </section>
        <section className="weddingInfo">
          <h2>What’s included</h2>
          <ul className="weddingDetails">
            <li><h3>Guests, invitations and RSVPs</h3><p>Keep your guest list organised and see who’s coming.</p></li>
            <li><h3>Checklist, timeline and budget</h3><p>Track what’s due, what’s scheduled and what you’re spending.</p></li>
            <li><h3>Vendors and venues</h3><p>Explore local providers and keep your event’s bookings and contacts together.</p></li>
          </ul>
        </section>
      </>
    );
  }

  if (status === "loading") {
    return <StateBlock title="Loading your dashboard" message="Preparing your customer account, events, package, and planning access." />;
  }

  if (status === "error") {
    return <StateBlock title="Dashboard unavailable" message={message} />;
  }

  return (
    <section className="stack dashboardStack">
      <section className="hero compact customerHero">
        <div>
          <p className="eyebrow">Your planning space</p>
          <h1>{account ? account.account.name : "Your Ellenor Events workspace"}</h1>
          <p>Welcome, {user?.name ?? "to your Ellenor Events account"}. Everything you are planning lives here.</p>
        </div>
        <div className={`summaryPill ${tone}`}>
          <span>{isEarlyAccess ? "Access" : subscription && subscriptionIsWriteActive(subscription) ? "Active package" : "Access"}</span>
          <strong>{isEarlyAccess ? "Early Access" : subscription?.package_name ?? "No active package"}</strong>
        </div>
      </section>

      <section className="grid dashboardLeadGrid" id="events">
        <article className="panel actionPanel dashboardEventsPanel">
          <div className="sectionHeader">
            <div>
              <p className="eyebrow">Your events</p>
              <h2>{activeEventCount ? "Continue planning" : "Begin with your event"}</h2>
            </div>
            <span className="badge">{data?.projects.length ?? 0} connected</span>
          </div>
          {data?.projects.length ? (
            <div className="stack">
              {data.projects.map((event) => (
                <EventCard key={event.id} id={event.id} title={event.title} role={event.role ?? "Member"} type={event.type} date={event.event_date ? formatDate(event.event_date) : "Date to be confirmed"} status={event.status} onOpen={() => setActiveProjectId(event.id)} />
              ))}
            </div>
          ) : (
            <div className="stack">
              <p className="leadText">Create your first event workspace to bring together your guests, team, timeline and decisions.</p>
              {isEarlyAccess || (subscription && subscriptionIsWriteActive(subscription)) ? <ProjectOnboardingForm onCreated={() => void loadDashboard()} /> : <StateBlock title="Event access is not active yet" message="Choose an active package to create an event workspace." action={{ href: "/packages", label: "View packages" }} />}
            </div>
          )}
          {data?.projects.length ? (
            <details className="inlineDisclosure">
              <summary>Start another event</summary>
              <ProjectOnboardingForm onCreated={() => void loadDashboard()} />
            </details>
          ) : null}
        </article>

        <aside className="panel dashboardNextPanel">
          <p className="eyebrow">Next step</p>
          <h2>{data?.projects.length ? "Open your event" : "Set the foundation"}</h2>
          <p>{data?.projects.length ? "Choose an event to see its planning tools and the people working with you." : "Your private planning space is ready. Add the event details when you are ready to begin."}</p>
          <div className="usageSummary">
            <span>{eventsEntitlement ? `Events available: ${entitlementQuantity(eventsEntitlement)}` : isEarlyAccess ? "Planning access is ready" : "Event access is not active"}</span>
            <strong>{activeEventCount} active event{activeEventCount === 1 ? "" : "s"}</strong>
          </div>
          {entitlementHighlights.length ? (
            <div className="usageList compactUsageList">
              {entitlementHighlights.slice(0, 4).map((entitlement) => <div className="usageRow" key={entitlement.id}><span>{entitlementName(entitlement.key)}</span><strong>{entitlementQuantity(entitlement)}</strong></div>)}
            </div>
          ) : null}
        </aside>
      </section>

      <section className={`grid ${isEarlyAccess ? "twoColumns" : "threeColumns"}`}>
        {!isEarlyAccess ? <article className="panel dashboardCard">
          <p className="eyebrow">Package</p>
          <h2>{subscription?.package_name ?? "No active package yet"}</h2>
          {subscription ? <><p className="statusLine">{customerStatusLabel(subscriptionLifecycleStatus(subscription))}</p><p>{formatAmount(subscription.amount_minor, subscription.currency)} / {formatBillingInterval(subscription.billing_interval)}</p><p className="helperText">{subscription.current_period_end ? `Renews or expires on ${formatDate(subscription.current_period_end)}` : "Your package period is not set yet."}</p></> : <p className="helperText">Choose a package to activate event planning access.</p>}
          <Link className="ghostButton" href="/billing">View billing</Link>
        </article> : null}
        <article className="panel dashboardCard">
          <p className="eyebrow">Planning focus</p>
          <h2>Keep the important things close</h2>
          <p>{data?.projects.length ? "Open an event to manage guests, vendors, budget, timeline and your planning team according to your role." : "Your event workspace will bring the planning details together in one calm place."}</p>
          <p className="helperText">Only information supported by your account and event data appears here.</p>
        </article>
        <article className="panel dashboardCard">
          <p className="eyebrow">Your account</p>
          <h2>{account?.account.name ?? "Customer account"}</h2>
          <p>{isEarlyAccess ? "Your planning workspace is available during Early Access." : `Account status: ${account ? customerStatusLabel(account.account.status) : "Active"}.`}</p>
          <Link className="ghostButton" href="/account">Account details</Link>
        </article>
      </section>
    </section>
  );
}
