"use client";

import { FormEvent, useState } from "react";
import { ApiError, apiGet, apiPost, apiPut } from "../lib/api";

type Entry = { id: string; name: string; category: string; aliases: string[]; provider_user_id: string | null };

export function AccountSupplierDirectory({ projectId, onSaved }: { projectId: string; onSaved: () => Promise<void> }) {
  const [query, setQuery] = useState("");
  const [entries, setEntries] = useState<Entry[] | null>(null);
  const [pending, setPending] = useState(false);
  const [notice, setNotice] = useState("");
  const [unavailable, setUnavailable] = useState(false);
  const [editing, setEditing] = useState<string | null>(null);
  const [aliases, setAliases] = useState("");
  const path = `/projects/${projectId}/vendors`;

  async function search(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setPending(true);
    setNotice("");
    try {
      setEntries(await apiGet<Entry[]>(`${path}/supplier-directory?${new URLSearchParams({ q: query.trim() })}`));
    } catch (error) {
      if (error instanceof ApiError && error.status === 403) setUnavailable(true);
      else setNotice("The account directory could not load. Please try again.");
    } finally { setPending(false); }
  }

  async function attach(entry: Entry) {
    setPending(true);
    try {
      await apiPost(`${path}`, { name: entry.name, category: entry.category, supplier_identity_id: entry.id });
      await onSaved();
      setNotice("Supplier added to this event.");
    } catch (error) { setNotice(error instanceof Error ? error.message : "Could not add this supplier."); }
    finally { setPending(false); }
  }

  async function saveAliases(entry: Entry) {
    setPending(true);
    try {
      const updated = await apiPut<Entry, { aliases: string[] }>(`${path}/supplier-directory/${entry.id}/aliases`, {
        aliases: aliases.split("\n").map((value) => value.trim()).filter(Boolean)
      });
      setEntries((current) => current?.map((item) => item.id === entry.id ? updated : item) ?? null);
      setEditing(null);
      setNotice("Trading names saved.");
    } catch (error) { setNotice(error instanceof Error ? error.message : "Could not save trading names."); }
    finally { setPending(false); }
  }

  if (unavailable) return null;
  return <section className="stack" aria-label="Account supplier directory">
    <form className="stack" onSubmit={(event) => void search(event)}>
      <label className="formField">Search your account suppliers
        <input value={query} maxLength={120} onChange={(event) => setQuery(event.target.value)} placeholder="Business or trading name" />
      </label>
      <button className="secondaryButton" disabled={pending} type="submit">Find saved suppliers</button>
    </form>
    {entries?.length === 0 ? <p>No saved suppliers match. You can add a new supplier below.</p> : null}
    {entries?.length ? <ul className="stack supplierMatches">{entries.map((entry) => <li key={entry.id}>
      <div><strong>{entry.name}</strong><p className="helperText">{entry.category}{entry.aliases.length ? ` · ${entry.aliases.join(", ")}` : ""}</p>
        {editing === entry.id ? <label className="formField">Trading names, one per line<textarea value={aliases} onChange={(event) => setAliases(event.target.value)} /></label> : null}
      </div>
      <div className="buttonRow"><button className="secondaryButton" disabled={pending} type="button" onClick={() => void attach(entry)}>Add to event</button>
        {editing === entry.id ? <button className="ghostButton" disabled={pending} type="button" onClick={() => void saveAliases(entry)}>Save names</button> :
          <button className="ghostButton" disabled={pending} type="button" onClick={() => { setEditing(entry.id); setAliases(entry.aliases.join("\n")); }}>Trading names</button>}
      </div>
    </li>)}</ul> : null}
    {notice ? <p role="status">{notice}</p> : null}
  </section>;
}
