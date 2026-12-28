"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { ApiError, apiGet } from "../lib/api";
import { Icon } from "./Icon";
import { ProviderImage } from "./ProviderImage";
import { PageHeading } from "./PageHeading";

type VendorProfile = {
  user_id: string;
  business_name: string;
  category: string;
  category_aliases?: string[];
  search_keywords?: string[];
  location?: string | null;
  bio?: string | null;
  cover_image_url?: string | null;
};

export function VendorMarketplacePage() {
  const [vendors, setVendors] = useState<VendorProfile[]>([]);
  const [loadState, setLoadState] = useState<"loading" | "ready" | "error" | "restricted">("loading");
  const [attempt, setAttempt] = useState(0);
  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("");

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

  const categories = Array.from(new Set(vendors.flatMap((vendor) => [vendor.category, ...(vendor.category_aliases ?? [])]))).sort();
  const query = search.trim().toLowerCase();
  const visibleVendors = vendors.filter((vendor) => {
    const text = `${vendor.business_name} ${vendor.category} ${vendor.location ?? ""} ${vendor.bio ?? ""} ${(vendor.category_aliases ?? []).join(" ")} ${(vendor.search_keywords ?? []).join(" ")}`.toLowerCase();
    return (!query || text.includes(query)) && (!category || vendor.category === category || vendor.category_aliases?.includes(category));
  });

  return (
    <section className="stack vendorDirectory">
      <PageHeading eyebrow="Ellenor Events · Vendors" title="Find your service providers" description="Explore local businesses for your celebration. Open a profile to see services, prices and work before making an enquiry." />
      <section className="directoryFilters" aria-label="Search vendors">
        <label className="formField"><span>Search vendors</span><span className="searchControl"><Icon name="search" size={19} /><input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Name, service or location" /></span></label>
        <label className="formField"><span>Service category</span><select value={category} onChange={(event) => setCategory(event.target.value)}><option value="">All categories</option>{categories.map((item) => <option key={item} value={item}>{item}</option>)}</select></label>
      </section>
      {loadState === "loading" ? <p role="status">Loading vendors…</p> : null}
      {loadState === "error" || loadState === "restricted" ? <article className="panel emptyState"><h2>We couldn’t load vendors</h2><p role="alert">{loadState === "restricted" ? "Vendor profiles are unavailable with your current access." : "Please try again in a moment."}</p><button className="secondaryButton" type="button" onClick={() => { setLoadState("loading"); setAttempt(attempt + 1); }}>Try again</button></article> : null}
      {loadState === "ready" && !visibleVendors.length ? <article className="panel emptyState"><h2>{vendors.length ? "No matching vendors" : "No vendors published yet"}</h2><p>{vendors.length ? "Try another search or category." : "Published provider profiles will appear here."}</p>{vendors.length ? <button className="secondaryButton" type="button" onClick={() => { setSearch(""); setCategory(""); }}>Clear filters</button> : null}</article> : null}
      <section className="vendorDirectoryGrid" aria-label="Vendor profiles">
        {loadState === "ready" && visibleVendors.map((vendor) => (
          <article className="vendorDirectoryCard" key={vendor.user_id}>
            <Link className="vendorCardVisual" href={`/vendor-marketplace/${vendor.user_id}`} aria-label={`View ${vendor.business_name} profile`}>
              {vendor.cover_image_url ? <ProviderImage key={vendor.cover_image_url} src={vendor.cover_image_url} alt="" sizes="(max-width: 640px) 100vw, (max-width: 1100px) 50vw, 33vw" /> : <span className="vendorImageFallback" aria-hidden="true"><Icon name="grid" size={30} /><span>{vendor.category}</span></span>}
            </Link>
            <div className="vendorCardContent">
              <p className="eyebrow">{vendor.category}</p><h2>{vendor.business_name}</h2>
              {vendor.location ? <p className="vendorLocation">{vendor.location}</p> : null}
              {vendor.bio ? <p className="vendorCardBio">{vendor.bio}</p> : null}
              <Link className="secondaryButton vendorCardAction" href={`/vendor-marketplace/${vendor.user_id}`}>View profile <Icon name="chevron-right" size={16} /></Link>
            </div>
          </article>
        ))}
      </section>
    </section>
  );
}
