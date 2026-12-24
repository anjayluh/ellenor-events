"use client";

import { useCallback, useEffect, useState } from "react";
import { apiGet, apiPut } from "../lib/api";
import type { EventFunction } from "../lib/event-functions";

type FunctionSelection = { function_ids: string[] };

export function SupplierFunctions({ projectId, vendorId, canEdit }: { projectId: string; vendorId: string; canEdit: boolean }) {
  const path = `/projects/${projectId}/vendors/${vendorId}/functions`;
  const [functions, setFunctions] = useState<EventFunction[] | null>(null);
  const [selected, setSelected] = useState<string[]>([]);
  const [saved, setSaved] = useState<string[]>([]);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    setError("");
    try {
      const [options, assignment] = await Promise.all([apiGet<EventFunction[]>(`/projects/${projectId}/functions`), apiGet<FunctionSelection>(path)]);
      setFunctions(options);
      setSelected(assignment.function_ids);
      setSaved(assignment.function_ids);
    } catch {
      setError("The function assignments could not be loaded.");
    }
  }, [path, projectId]);

  useEffect(() => { void load(); }, [load]);

  async function save() {
    setBusy(true);
    setError("");
    setNotice("");
    try {
      const result = await apiPut<FunctionSelection, FunctionSelection>(path, { function_ids: selected });
      setSaved(result.function_ids);
      setSelected(result.function_ids);
      setNotice("Supplier functions saved.");
    } catch {
      setError("The functions could not be saved. Check your access and try again.");
    } finally {
      setBusy(false);
    }
  }

  const changed = selected.length !== saved.length || selected.some((id) => !saved.includes(id));
  return <section className="stack">
    <h3>Functions served</h3>
    {!functions && !error ? <p role="status">Loading functions…</p> : null}
    {functions && !saved.length ? <p>Event-wide supplier. No individual functions are assigned.</p> : null}
    {functions && canEdit && functions.length ? <fieldset className="stack" disabled={busy}>
      <legend>Choose every function this supplier serves</legend>
      {functions.map((item) => <label className="checkboxField" key={item.id}>
        <input type="checkbox" checked={selected.includes(item.id)} onChange={(event) => setSelected((current) => event.target.checked ? [...current, item.id] : current.filter((id) => id !== item.id))} /> {item.name}
      </label>)}
      <button className="secondaryButton" type="button" disabled={!changed || busy} onClick={() => void save()}>Save functions</button>
    </fieldset> : null}
    {functions && !canEdit && saved.length ? <p>{functions.filter((item) => saved.includes(item.id)).map((item) => item.name).join(", ")}</p> : null}
    {error ? <p role="alert">{error}</p> : null}
    {!functions && error ? <button type="button" className="secondaryButton" onClick={() => void load()}>Retry</button> : null}
    {notice ? <p role="status">{notice}</p> : null}
  </section>;
}
