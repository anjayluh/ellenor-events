"use client";

import { useEffect, useState } from "react";
import { apiGet, apiPost } from "../lib/api";

type Identity = { id: string; account_id: string; name: string; category: string; aliases: string[]; linked: boolean };

export function AdminSupplierReview({ canManage }: { canManage: boolean }) {
  const [entries, setEntries] = useState<Identity[]>([]);
  const [source, setSource] = useState("");
  const [target, setTarget] = useState("");
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);
  const selected = entries.find((entry) => entry.id === source);
  const destination = entries.find((entry) => entry.id === target);

  async function load() {
    try { setEntries(await apiGet<Identity[]>("/admin/supplier-identities")); }
    catch (error) { setNotice(error instanceof Error ? error.message : "Could not load supplier identities."); }
  }

  useEffect(() => { void load(); }, []);

  async function decide(action: "merge" | "distinct") {
    if (!selected || !destination || !window.confirm(action === "merge"
      ? `Merge ${selected.name} into ${destination.name}? Event records will be retained.`
      : `Record that ${selected.name} and ${destination.name} are distinct?`)) return;
    setBusy(true);
    try {
      await apiPost(`/admin/supplier-identities/${action}`, { source_id: source, target_id: target });
      setNotice(action === "merge" ? "Businesses merged." : "Distinct-business decision recorded.");
      setSource(""); setTarget("");
      await load();
    } catch (error) { setNotice(error instanceof Error ? error.message : "Review could not be saved."); }
    finally { setBusy(false); }
  }

  return <article className="panel actionPanel stack">
    <p className="eyebrow">Supplier identities</p><h2>Review businesses</h2>
    <p>Compare account-scoped records. Merges are restricted to unlinked businesses without conflicting event or invitation history.</p>
    <label className="formField">Business to review<select value={source} onChange={(event) => { setSource(event.target.value); setTarget(""); }}>
      <option value="">Select a business</option>{entries.map((entry) => <option key={entry.id} value={entry.id}>{entry.name} · {entry.category} · {entry.account_id.slice(0, 8)}</option>)}
    </select></label>
    <label className="formField">Compare with<select value={target} onChange={(event) => setTarget(event.target.value)}>
      <option value="">Select a business in the same account</option>{entries.filter((entry) => selected && entry.account_id === selected.account_id && entry.id !== source).map((entry) => <option key={entry.id} value={entry.id}>{entry.name} · {entry.category}</option>)}
    </select></label>
    {selected && destination ? <p>{selected.name} ({selected.aliases.join(", ") || "no trading names"}) → {destination.name} ({destination.aliases.join(", ") || "no trading names"})</p> : null}
    {canManage ? <div className="buttonRow"><button className="secondaryButton" disabled={!destination || busy} onClick={() => void decide("distinct")}>Confirm distinct</button>
      <button className="primaryButton" disabled={!destination || busy || Boolean(selected?.linked || destination?.linked)} onClick={() => void decide("merge")}>Merge into selected</button></div> : null}
    {notice ? <p role="status">{notice}</p> : null}
  </article>;
}
