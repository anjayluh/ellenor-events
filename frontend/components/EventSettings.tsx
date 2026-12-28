"use client";

import { PageHeading } from "./PageHeading";

import Link from "next/link";
import { FormEvent, useState } from "react";
import { apiPatch, apiPost } from "../lib/api";
import type { EventType, Project } from "../lib/types";

export function EventSettings({ project }: { project: Project }) {
  const [current, setCurrent] = useState(project);
  const [title, setTitle] = useState(project.title);
  const [date, setDate] = useState(project.event_date ?? "");
  const [type, setType] = useState<EventType>(project.type);
  const [message, setMessage] = useState("");
  const [failed, setFailed] = useState(false);
  const [busy, setBusy] = useState(false);
  const canEdit = ["OWNER", "PARTNER", "COMMITTEE_CHAIR"].includes(current.role ?? "");
  const canArchive = ["OWNER", "PARTNER"].includes(current.role ?? "");
  const changed = title.trim() !== current.title || (date || null) !== current.event_date || type !== current.type;

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!canEdit || !changed || title.trim().length < 4 || busy) return;
    setBusy(true); setMessage(""); setFailed(false);
    try {
      const updated = await apiPatch<Project, { title: string; event_date: string | null; type: EventType }>(`/projects/${current.id}`, { title: title.trim(), event_date: date || null, type });
      setCurrent(updated); setTitle(updated.title); setDate(updated.event_date ?? ""); setType(updated.type);
      setMessage("Event details saved.");
    } catch (error) {
      setFailed(true); setMessage(error instanceof Error ? error.message : "Could not save event details.");
    } finally { setBusy(false); }
  }

  async function changeArchive() {
    const action = current.status === "archived" ? "restore" : "archive";
    if (!canArchive || busy || !window.confirm(action === "archive" ? "Archive this event? Its history will be preserved." : "Restore this event?")) return;
    setBusy(true); setMessage(""); setFailed(false);
    try {
      const updated = await apiPost<Project, Record<string, never>>(`/projects/${current.id}/${action}`, {});
      setCurrent(updated); setMessage(action === "archive" ? "Event archived." : "Event restored.");
    } catch (error) {
      setFailed(true); setMessage(error instanceof Error ? error.message : "Could not update event status.");
    } finally { setBusy(false); }
  }

  return <div className="stack">
    <Link className="ghostButton" href={`/events/${current.id}`}>← Back to event overview</Link>
    <PageHeading eyebrow="Event workspace" title="Event settings" description="Update the details your planning team sees." />
    <section className="panel actionPanel">
      <h2>Event details</h2>
      {canEdit ? <form className="stack" onSubmit={save}>
        <label className="formField">Event name<input value={title} minLength={4} required onChange={(event) => setTitle(event.target.value)} /></label>
        <label className="formField">Event type<select value={type} disabled={current.type === "linked"} onChange={(event) => setType(event.target.value as EventType)}>
          <option value="wedding">Wedding</option><option value="introduction">Introduction</option>
          {current.type === "linked" ? <option value="linked">Linked event</option> : null}
        </select></label>
        <label className="formField">Event date<input type="date" value={date} onChange={(event) => setDate(event.target.value)} /><span className="helperText">Leave blank if the date is not confirmed.</span></label>
        <div className="buttonRow"><button className="primaryButton" disabled={busy || !changed || title.trim().length < 4}>{busy ? "Saving…" : "Save changes"}</button></div>
      </form> : <p>You do not have permission to edit event details.</p>}
      {message ? <p role={failed ? "alert" : "status"}>{message}</p> : null}
    </section>
    <section className="panel actionPanel"><h2>Planning and people</h2>
      <p>Manage ceremony venues and schedules in Functions. Invite collaborators through Team access.</p>
      <div className="buttonRow">
        <Link className="secondaryButton" href={`/functions?project=${current.id}`}>Manage functions</Link>
        {["OWNER", "PARTNER"].includes(current.role ?? "") ?
          <Link className="secondaryButton" href={`/invites?project=${current.id}&role=PARTNER`}>Invite a co-owner</Link> : null}
      </div>
    </section>
    {canArchive ? <section className="panel actionPanel"><h2>Event status</h2><p>Archiving preserves the event and its history.</p>
      <button className="ghostButton danger" disabled={busy} onClick={() => void changeArchive()}>{current.status === "archived" ? "Restore event" : "Archive event"}</button>
    </section> : null}
  </div>;
}
