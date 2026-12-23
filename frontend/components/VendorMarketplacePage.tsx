"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { ApiError, apiGet, apiPost } from "../lib/api";
import type { Project } from "../lib/types";
import { useActiveProject } from "../lib/useActiveProject";
import { EventScopedHeader } from "./EventWorkspaceGuard";

type VendorProfile = { user_id: string; business_name: string; category: string; contact_email?: string | null; contact_phone?: string | null; location?: string | null; bio?: string | null; status: string; cover_image_url?: string | null };
type Portfolio = { id: string; title: string; image_url: string; caption?: string | null };

function canBook(project?: Project | null) {
  return Boolean(project?.role === "OWNER" || project?.role === "PARTNER" || project?.role === "COMMITTEE_CHAIR" || project?.permissions?.includes("vendors.manage"));
}

export function VendorMarketplacePage() {
  const { projects, project, selectProject } = useActiveProject();
  const [vendors, setVendors] = useState<VendorProfile[]>([]);
  const [loadState, setLoadState] = useState<"loading" | "ready" | "error" | "restricted">("loading");
  const [attempt, setAttempt] = useState(0);
  const [portfolio, setPortfolio] = useState<Record<string, Portfolio[]>>({});
  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("");
  const [notice, setNotice] = useState("Browse active service providers and request meetings for the selected event.");
  const [processing, setProcessing] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    void apiGet<VendorProfile[]>("/vendors/marketplace").then((items) => {
      if (!active) return;
      setVendors(items);
      setLoadState("ready");
    }).catch((error: unknown) => {
      if (!active) return;
      setLoadState(error instanceof ApiError && [401, 403].includes(error.status) ? "restricted" : "error");
    });
    return () => { active = false; };
  }, [attempt]);

  async function loadPortfolio(vendorUserId: string) {
    try {
      const items = await apiGet<Portfolio[]>(`/vendors/marketplace/${vendorUserId}/portfolio`);
      setPortfolio((current) => ({ ...current, [vendorUserId]: items }));
    } catch {
      setNotice("We couldn't load that gallery. Try opening it again.");
    }
  }

  async function requestMeeting(vendorUserId: string) {
    if (!project || processing) return;
    setProcessing(`book-${vendorUserId}`);
    setNotice("Requesting vendor meeting...");
    try {
      await apiPost(`/vendors/projects/${project.id}/bookings`, { vendor_user_id: vendorUserId, status: "meeting_requested", meeting_notes: `Meeting requested for ${project.title}` });
      setNotice("Meeting request recorded. The vendor can see it in their portal.");
    } catch (error) {
      setNotice(error instanceof Error ? error.message : "Could not request vendor meeting.");
    } finally {
      setProcessing(null);
    }
  }

  const categories = Array.from(new Set(vendors.map((vendor) => vendor.category))).sort();
  const visibleVendors = vendors.filter((vendor) => {
    const haystack = `${vendor.business_name} ${vendor.category} ${vendor.location ?? ""} ${vendor.bio ?? ""}`.toLowerCase();
    return (!search.trim() || haystack.includes(search.trim().toLowerCase())) && (!category || vendor.category === category);
  });

  return (
    <section className="stack">
      <article className="hero compact"><p className="eyebrow">Vendor Marketplace</p><h1>Find trusted service providers</h1><p>Select an event, review vendor work, and request a meeting without mixing vendors into guest invites or committee access.</p></article>
      {projects.length ? <EventScopedHeader projects={projects} project={project} onSelect={selectProject} /> : null}
      <p className="helperText" role="status">{notice}</p>
      <section className="marketplaceToolbar panel" aria-label="Marketplace search and filters">
        <div><p className="eyebrow">Find your fit</p><h2>Providers for your celebration</h2><p className="helperText">Browse local businesses by craft, location and approach. Open a profile to see their catalogue before you make contact.</p></div>
        <div className="marketplaceFilters">
          <label className="formField"><span className="srOnly">Search providers</span><input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search providers, services or locations" /></label>
          <label className="formField"><span className="srOnly">Filter by category</span><select value={category} onChange={(event) => setCategory(event.target.value)}><option value="">All categories</option>{categories.map((item) => <option key={item} value={item}>{item}</option>)}</select></label>
        </div>
      </section>
      <section className="grid threeColumns marketplaceGrid">
        {visibleVendors.map((vendor) => (
          <article className="providerCard panel resourceCard" key={vendor.user_id}>
            <Link className="providerCardImage imagePreview" href={`/vendor-marketplace/${vendor.user_id}`} aria-label={`Open ${vendor.business_name}`} style={vendor.cover_image_url ? { backgroundImage: `url(${vendor.cover_image_url})` } : undefined}>
              {!vendor.cover_image_url ? <span>{vendor.category}</span> : null}
            </Link>
            <div className="providerCardBody"><p className="eyebrow">{vendor.category}</p><h2>{vendor.business_name}</h2><p>{vendor.bio ?? "A local provider ready to help shape your event."}</p><p className="providerLocation">{vendor.location ?? "Uganda"}</p></div>
            <div className="buttonRow providerCardActions">
              <Link className="primaryButton" data-icon="↗" href={`/vendor-marketplace/${vendor.user_id}`}>View profile</Link>
              <button className="ghostButton" data-icon="▦" type="button" onClick={() => void loadPortfolio(vendor.user_id)}>Gallery</button>
              <button className="ghostButton" data-icon="✉" disabled={!canBook(project) || Boolean(processing)} type="button" onClick={() => void requestMeeting(vendor.user_id)}>{processing === `book-${vendor.user_id}` ? "Requesting..." : "Request meeting"}</button>
            </div>
            {portfolio[vendor.user_id]?.length ? <div className="portfolioGrid">{portfolio[vendor.user_id].map((item) => <figure key={item.id}><div aria-label={item.title} className="portfolioThumb imagePreview" role="img" style={{ backgroundImage: `url(${item.image_url})` }} /><figcaption>{item.title}</figcaption></figure>)}</div> : null}
          </article>
        ))}
        {loadState === "loading" ? <p role="status">Loading providers…</p> : null}
        {loadState === "error" || loadState === "restricted" ? <article className="panel emptyState"><h2>We couldn&apos;t open the marketplace</h2><p role="alert">{loadState === "restricted" ? "This catalogue is not available with your current access." : "The provider catalogue couldn't load. Please try again."}</p><button className="secondaryButton" type="button" onClick={() => { setLoadState("loading"); setAttempt(attempt + 1); }}>Try again</button></article> : null}
        {loadState === "ready" && !visibleVendors.length ? <article className="panel emptyState"><h2>{vendors.length ? "No matching providers" : "No providers published yet"}</h2><p>{vendors.length ? "Try a different search or clear the category filter." : "Providers will appear here as their profiles are published."}</p></article> : null}
      </section>
    </section>
  );
}
