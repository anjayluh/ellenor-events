"use client";

import Link from "next/link";
import { FormEvent, useState } from "react";
import { apiGet, apiPut } from "../lib/api";

type ListedProvider = { user_id: string; business_name: string; category: string; location: string | null };

export function SupplierDirectoryPicker({ projectId, onSaved }: { projectId: string; onSaved: () => Promise<void> }) {
  const [search, setSearch] = useState("");
  const [results, setResults] = useState<ListedProvider[] | null>(null);
  const [pending, setPending] = useState<string | null>(null);
  const [queryError, setQueryError] = useState(false);
  const [notice, setNotice] = useState("");

  async function find(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setPending("search");
    setQueryError(false);
    setNotice("");
    setResults(null);
    try {
      const params = new URLSearchParams({ q: search.trim(), limit: "12" });
      setResults(await apiGet<ListedProvider[]>(`/vendors/marketplace?${params}`));
    } catch {
      setQueryError(true);
    } finally {
      setPending(null);
    }
  }

  async function attach(provider: ListedProvider) {
    setPending(provider.user_id);
    setNotice("");
    try {
      await apiPut(`/projects/${projectId}/vendors/marketplace/${provider.user_id}`, {});
      await onSaved();
      setNotice(`${provider.business_name} is on your event shortlist. No invitation was sent.`);
    } catch (failure) {
      setNotice(failure instanceof Error ? failure.message : "Could not add that provider. Try again.");
    } finally {
      setPending(null);
    }
  }

  return <section className="stack" aria-label="Registered providers">
    <form className="stack" onSubmit={(event) => void find(event)}>
      <label className="formField">Search registered providers
        <input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Business, service or location" maxLength={120} />
      </label>
      <div className="buttonRow">
        <button type="submit" className="secondaryButton" disabled={pending !== null}>{pending === "search" ? "Searching…" : queryError ? "Try search again" : "Search directory"}</button>
        <Link href="/vendor-marketplace">Browse marketplace</Link>
      </div>
    </form>
    {queryError ? <p role="alert">The directory could not load. Try the same search again.</p> : null}
    {results?.length === 0 ? <p>No registered providers match. Try another search or add the supplier below.</p> : null}
    {results?.length ? <ul className="stack supplierMatches">
      {results.map((provider) => <li key={provider.user_id}>
        <div><Link href={`/vendor-marketplace/${provider.user_id}`}>{provider.business_name}</Link><p className="helperText">{provider.category}{provider.location ? ` · ${provider.location}` : ""}</p></div>
        <button className="secondaryButton" type="button" disabled={pending !== null} onClick={() => void attach(provider)}>Add to event</button>
      </li>)}
    </ul> : null}
    {notice ? <p role="status">{notice}</p> : null}
  </section>;
}
