"use client";

import { FormEvent, useCallback, useEffect, useState } from "react";
import { apiDelete, apiGet, apiPatch, apiPost } from "../lib/api";

type Space = { id: string; name: string; description: string | null; capacity: number | null };

export function VendorSpaces({ projectId, vendorId, canEdit }: { projectId: string; vendorId: string; canEdit: boolean }) {
  const path = `/projects/${projectId}/vendors/${vendorId}/spaces`;
  const [spaces, setSpaces] = useState<Space[] | null>(null);
  const [editing, setEditing] = useState<Space | null>(null);
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);
  const load = useCallback(async () => {
    try { setSpaces(await apiGet<Space[]>(path)); }
    catch { setNotice("Could not load venue spaces. Please try again."); }
  }, [path]);
  useEffect(() => { void load(); }, [load]);

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const element = event.currentTarget;
    const form = new FormData(element);
    const payload = { name: String(form.get("name")), description: String(form.get("description") || "") || null, capacity: form.get("capacity") ? Number(form.get("capacity")) : null };
    setBusy(true);
    try {
      if (editing) await apiPatch(`${path}/${editing.id}`, payload);
      else await apiPost(path, payload);
      element.reset();
      setEditing(null);
      setNotice("Venue space saved.");
      await load();
    } catch (error) { setNotice(error instanceof Error ? error.message : "Could not save the space."); }
    finally { setBusy(false); }
  }

  async function remove(space: Space) {
    if (!window.confirm(`Remove ${space.name} from this venue?`)) return;
    setBusy(true);
    try { await apiDelete(`${path}/${space.id}`); setNotice("Venue space removed."); if (editing?.id === space.id) setEditing(null); await load(); }
    catch (error) { setNotice(error instanceof Error ? error.message : "Could not remove the space."); }
    finally { setBusy(false); }
  }

  return <section className="stack">
    <h3>Venue spaces</h3>
    <p>Keep individual halls and bookable spaces separate from the venue business.</p>
    {notice ? <p role="status">{notice}</p> : null}
    {spaces === null ? <button type="button" className="secondaryButton" onClick={() => void load()}>Load spaces</button>
      : spaces.length ? <ul className="stack">{spaces.map((space) => <li key={space.id}>
        <strong>{space.name}</strong>{space.capacity ? ` · Capacity ${space.capacity}` : ""}<p>{space.description}</p>
        {canEdit ? <div className="buttonRow"><button type="button" className="ghostButton" onClick={() => setEditing(space)}>Edit</button>
          <button type="button" className="ghostButton danger" disabled={busy} onClick={() => void remove(space)}>Remove</button></div> : null}
      </li>)}</ul> : <p>No spaces added yet.</p>}
    {canEdit ? <form key={editing?.id ?? "new"} className="stack" onSubmit={(event) => void save(event)}>
      <label className="formField">Space name<input name="name" required minLength={2} maxLength={180} defaultValue={editing?.name ?? ""} /></label>
      <label className="formField">Capacity<input name="capacity" type="number" min="1" step="1" defaultValue={editing?.capacity ?? ""} /></label>
      <label className="formField">Description<textarea name="description" maxLength={4000} defaultValue={editing?.description ?? ""} /></label>
      <div className="buttonRow"><button className="primaryButton" disabled={busy} type="submit">{editing ? "Save space" : "Add space"}</button>
        {editing ? <button className="ghostButton" type="button" onClick={() => setEditing(null)}>Cancel</button> : null}</div>
    </form> : null}
  </section>;
}
