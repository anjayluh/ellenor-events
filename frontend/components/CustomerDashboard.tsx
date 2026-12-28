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
import { PlanningIllustration } from "./PlanningIllustration";
import { PageHeading } from "./PageHeading";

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
            <p>Bring your guest list, invitations, RSVPs, budget, checklist, and vendors together in one place.</p>
            <div className="buttonRow">
              <Link className="primaryButton" href="/register">Start planning your wedding</Link>
              <Link className="secondaryButton" href="/login">Sign in</Link>
            </div>
          </div>
          <Image className="weddingHeroArt" src="/assets/ellenor-wedding-setup.webp" width={1536} height={1024} sizes="(max-width: 767px) 90vw, 480px" alt="Editorial image of a Ugandan wedding team preparing a floral ceremony aisle" priority />
          <a className="weddingExplore" href="#how-it-works">Explore how it works <span aria-hidden="true">↓</span></a>
        </section>
        <section className="planningJourney" id="how-it-works">
          <div className="sectionHeading"><p className="eyebrow">From first idea to celebration</p><h2>How planning comes together</h2></div>
          <ol className="planningJourneySteps">
            <li><PlanningIllustration kind="event" /><span className="journeyNumber">01 · Set the scene</span><h3>Create your event</h3><p>Start a space for your Kwanjula, church wedding or reception.</p></li>
            <li><PlanningIllustration kind="people" /><span className="journeyNumber">02 · Bring people in</span><h3>Plan with your team</h3><p>Invite your partner or committee. Keep guests and RSVP responses together.</p></li>
            <li><PlanningIllustration kind="details" /><span className="journeyNumber">03 · Keep track</span><h3>Bring the details together</h3><p>Manage vendors, the budget, checklist and programme in one event workspace.</p></li>
          </ol>
          <Link className="primaryButton" href="/register">Start planning</Link>
        </section>
        <section className="professionalPlanning" aria-labelledby="professional-planning-title">
          <div className="professionalPlanningIntro">
            <p className="eyebrow">Ellenor Events · Professional planning</p>
            <h2 id="professional-planning-title">A little more help bringing your vision to life?</h2>
            <p>Already planning your wedding? If you would like expert support, our team can help with the details, from the first conversation to the wedding day.</p>
            <Link className="secondaryButton" href="/services">Explore our planning services <span aria-hidden="true">→</span></Link>
          </div>
          <ul className="professionalPlanningServices" aria-label="Professional planning services">
            <li><span aria-hidden="true">01</span><div><h3>Full wedding planning</h3><p>Thoughtful support from initial vision to the celebration.</p></div></li>
            <li><span aria-hidden="true">02</span><div><h3>Wedding day coordination</h3><p>A dedicated team to keep the day flowing smoothly.</p></div></li>
            <li><span aria-hidden="true">03</span><div><h3>Planning consultations</h3><p>Practical guidance for couples planning at their own pace.</p></div></li>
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
      <PageHeading eyebrow="Your planning space" title={account ? account.account.name : "Your Ellenor Events workspace"}
        description={`Welcome, ${user?.name ?? "to your Ellenor Events account"}. Everything you are planning lives here.`}
        actions={<div className={`summaryPill ${tone}`}>
          <span>{isEarlyAccess ? "Access" : subscription && subscriptionIsWriteActive(subscription) ? "Active package" : "Access"}</span>
          <strong>{isEarlyAccess ? "Early Access" : subscription?.package_name ?? "No active package"}</strong>
        </div>} />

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
          <p className="eyebrow">Account usage</p>
          <h2>Workspace access</h2>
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
          <p className="eyebrow">Your account</p>
          <h2>{account?.account.name ?? "Customer account"}</h2>
          <p>{isEarlyAccess ? "Your planning workspace is available during Early Access." : `Account status: ${account ? customerStatusLabel(account.account.status) : "Active"}.`}</p>
          <Link className="ghostButton" href="/account">Account details</Link>
        </article>
      </section>
    </section>
  );
}
