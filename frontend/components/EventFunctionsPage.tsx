"use client";

import Link from "next/link";
import { useCallback, useEffect, useState, type FormEvent } from "react";
import { apiDelete, apiGet, apiPost, apiPut } from "../lib/api";
import { formatDate } from "../lib/customer-display";
import { formatFunctionTime, type EventFunction } from "../lib/event-functions";
import type { Project } from "../lib/types";
import { useActiveProject } from "../lib/useActiveProject";
import { EventWorkspaceGuard } from "./EventWorkspaceGuard";

type FunctionDraft = Omit<EventFunction, "id">;
type Attendance = "NOT_RECORDED" | "ATTENDED" | "ABSENT";
type Assignment = {
  guest_id: string;
  invitation_status: "INVITED" | "PREPARED" | "SENT";
  rsvp_status: "PENDING" | "ATTENDING" | "DECLINED";
  attendance_status: Attendance;
  requirements: string | null;
};
type Guest = { id: string; display_name: string; email: string | null };
type Counts = { unique_guests: number; functions: Record<string, Record<Assignment["rsvp_status"], number>> };
const emptyDraft: FunctionDraft = { name: "", function_type: "", event_date: null, venue: null, starts_at: null, ends_at: null, position: 0 };

function localTime(value: string | null) {
  return value ? new Date(new Date(value).getTime() + 3 * 60 * 60 * 1000).toISOString().slice(0, 16) : "";
}

function messageFor(error: unknown) {
  return error instanceof Error ? error.message : "We couldn't complete that action. Try again.";
}

function FunctionGuests({ root, item, onChange }: { root: string; item: EventFunction; onChange: () => Promise<void> }) {
  const assignmentsPath = `${root}/functions/${item.id}/guests`;
  const [assignments, setAssignments] = useState<Assignment[] | null>(null);
  const [guests, setGuests] = useState<Guest[]>([]);
  const [guestId, setGuestId] = useState("");
  const [filter, setFilter] = useState("ALL");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    let active = true;
    async function load() {
      try {
        const result = await apiGet<Assignment[]>(assignmentsPath);
        const all: Guest[] = [];
        for (let offset = 0; active; offset += 250) {
          const page = await apiGet<Guest[]>(`${root}/guests?limit=250&offset=${offset}`);
          all.push(...page);
          if (page.length < 250) break;
        }
        if (active) {
          setAssignments(result);
          setGuests(all);
        }
      } catch (failure) {
        if (active) setError(messageFor(failure));
      }
    }
    void load();
    return () => { active = false; };
  }, [assignmentsPath, root, attempt]);

  async function act(action: () => Promise<unknown>, success: string) {
    setBusy(true);
    setError("");
    setNotice("");
    try {
      await action();
      setAssignments(await apiGet<Assignment[]>(assignmentsPath));
      await onChange();
      setNotice(success);
    } catch (failure) {
      setError(messageFor(failure));
    } finally {
      setBusy(false);
    }
  }

  function save(id: string, prepared: boolean, attendance_status: Attendance, requirements: string | null) {
    return apiPut<Assignment, { prepared: boolean; attendance_status: Attendance; requirements: string | null }>(
      `${assignmentsPath}/${id}`, { prepared, attendance_status, requirements },
    );
  }

  if (!assignments) return <section className="panel" aria-busy={!error}>
    <p role={error ? "alert" : "status"}>{error || "Loading the guest list…"}</p>
    {error ? <button className="secondaryButton" type="button" onClick={() => { setError(""); setAttempt(attempt + 1); }}>Try again</button> : null}
  </section>;

  const available = guests.filter((guest) => !assignments.some((item) => item.guest_id === guest.id));
  const visible = assignments.filter((item) => {
    if (filter === "ALL") return true;
    if (filter === "NOT_SENT") return item.invitation_status !== "SENT";
    if (filter === "ATTENDED" || filter === "ABSENT") return item.attendance_status === filter;
    return item.rsvp_status === filter;
  });
  return (
    <section className="panel stack">
      <div><p className="eyebrow">Function guest list</p><h2>{item.name}</h2><p>Choose guests from your shared event list. Invitations, RSVPs and attendance are tracked separately for this function.</p></div>
      <form className="buttonRow" onSubmit={(event) => {
        event.preventDefault();
        if (guestId) void act(async () => { await save(guestId, false, "NOT_RECORDED", null); setGuestId(""); }, "Guest added to this function.");
      }}>
        <label className="formField">Add an existing guest<select value={guestId} onChange={(event) => setGuestId(event.target.value)}>
          <option value="">{available.length ? "Choose a guest" : "No unassigned guests"}</option>
          {available.map((guest) => <option key={guest.id} value={guest.id}>{guest.display_name}</option>)}
        </select></label>
        <button className="primaryButton" disabled={!guestId || busy} type="submit">Add to function</button>
        <Link className="secondaryButton" href={`/guests?project=${root.split("/").at(-1)}`}>Open event guest list</Link>
      </form>
      {error ? <p role="alert">{error}</p> : null}
      {notice ? <p role="status">{notice}</p> : null}
      {assignments.length > 0 ? <label className="formField">Show guests<select value={filter} onChange={(event) => setFilter(event.target.value)}>
        <option value="ALL">All assigned guests</option><option value="NOT_SENT">Invitation not sent</option>
        <option value="PENDING">Awaiting RSVP</option><option value="ATTENDING">Confirmed</option><option value="DECLINED">Declined</option>
        <option value="ATTENDED">Attended</option><option value="ABSENT">Absent</option>
      </select></label> : null}
      {!assignments.length ? <p>No guests assigned to this function yet.</p> : null}
      {assignments.length > 0 && !visible.length ? <p>No guests match this view.</p> : null}
      {visible.map((assignment) => {
        const guest = guests.find((candidate) => candidate.id === assignment.guest_id);
        const sent = assignment.invitation_status === "SENT";
        return <form className="panel stack" key={`${assignment.guest_id}-${assignment.attendance_status}-${assignment.requirements}-${assignment.invitation_status}`} onSubmit={(event) => {
          event.preventDefault();
          const fields = new FormData(event.currentTarget);
          const attendance = fields.get("attendance");
          const attendanceStatus = attendance === "ATTENDED" || attendance === "ABSENT" ? attendance : "NOT_RECORDED";
          void act(() => save(assignment.guest_id, fields.has("prepared"), attendanceStatus, String(fields.get("requirements") ?? "").trim() || null), "Guest details saved.");
        }}>
          <div><h3>{guest?.display_name ?? "Guest"}</h3>
            <p>{sent ? "Invitation sent" : assignment.invitation_status === "PREPARED" ? "Invitation prepared" : "Invited · not sent"} · {assignment.rsvp_status === "PENDING" ? "Awaiting RSVP" : assignment.rsvp_status === "ATTENDING" ? "Attending" : "Declined"}</p>
          </div>
          <div className="grid twoColumns">
            <label className="formField">Attendance<select name="attendance" defaultValue={assignment.attendance_status}>
              <option value="NOT_RECORDED">Not recorded</option><option value="ATTENDED">Attended</option><option value="ABSENT">Absent</option>
            </select></label>
            <label className="formField">Special requirements<input name="requirements" defaultValue={assignment.requirements ?? ""} maxLength={500} /></label>
          </div>
          {!sent ? <label><input name="prepared" type="checkbox" defaultChecked={assignment.invitation_status === "PREPARED"} /> Invitation prepared</label> : null}
          <div className="buttonRow">
            <button className="secondaryButton" type="submit" disabled={busy}>Save guest details</button>
            <button className="secondaryButton" type="button" disabled={busy || !guest?.email} onClick={() => {
              if (!window.confirm(`${sent ? "Resend" : "Send"} the email invitation to ${guest?.display_name} for ${item.name}?`)) return;
              void act(() => apiPost(`${root}/guests/${assignment.guest_id}/invite`, { function_ids: [item.id], resend: sent }), "Invitation sent.");
            }}>{sent ? "Resend invitation" : "Send invitation"}</button>
            {!sent && assignment.attendance_status === "NOT_RECORDED" && assignment.rsvp_status === "PENDING" ? <button className="ghostButton" type="button" disabled={busy} onClick={() => void act(() => apiDelete(`${assignmentsPath}/${assignment.guest_id}`), "Guest removed from this function.")}>Remove from function</button> : null}
          </div>
          {!guest?.email ? <p className="helperText">Add this guest&apos;s email on the event guest list before sending.</p> : null}
        </form>;
      })}
    </section>
  );
}

function FunctionWorkspace({ project }: { project: Project }) {
  const root = `/projects/${project.id}`;
  const canEdit = ["OWNER", "PARTNER", "COMMITTEE_CHAIR"].some((role) => role === project.role);
  const canManageGuests = canEdit || Boolean(project.permissions?.includes("guest_invites.manage"));
  const [items, setItems] = useState<EventFunction[] | null>(null);
  const [counts, setCounts] = useState<Counts | null>(null);
  const [selected, setSelected] = useState(() => typeof window === "undefined" ? "" : new URLSearchParams(window.location.search).get("function") ?? "");
  const [editing, setEditing] = useState<string | null>(null);
  const [draft, setDraft] = useState<FunctionDraft>(emptyDraft);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const loadCounts = useCallback(async () => {
    if (canManageGuests) setCounts(await apiGet<Counts>(`${root}/functions/guest-counts`));
  }, [canManageGuests, root]);
  const load = useCallback(async () => {
    setError("");
    try {
      setItems(await apiGet<EventFunction[]>(`${root}/functions`));
      await loadCounts();
    } catch (failure) {
      setError(messageFor(failure));
    }
  }, [loadCounts, root]);
  useEffect(() => { void load(); }, [load]);

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!draft.name.trim() || !draft.function_type.trim()) {
      setError("Enter a name and type for this function.");
      return;
    }
    setBusy(true);
    setNotice("");
    setError("");
    try {
      const path = `${root}/functions`;
      const item = editing ? await apiPut<EventFunction, FunctionDraft>(`${path}/${editing}`, draft) : await apiPost<EventFunction, FunctionDraft>(path, draft);
      setEditing(null);
      setSelected(item.id);
      setNotice("Function saved.");
      await load();
    } catch (failure) {
      setError(messageFor(failure));
    } finally {
      setBusy(false);
    }
  }

  const active = items?.find((item) => item.id === selected);
  return (
    <>
      <section className="hero compact">
        <p className="eyebrow">{project.title}</p><h1>Event functions</h1>
        <p>Keep your introduction, ceremony, reception and other celebrations together in one event.</p>
        <div className="buttonRow">
          {canEdit ? <button className="primaryButton" type="button" onClick={() => { setDraft({ ...emptyDraft, position: (items?.length ?? 0) * 10 }); setEditing(""); }}>Add function</button> : null}
          <Link className="secondaryButton" href={`/events/${project.id}`}>Event overview</Link>
        </div>
      </section>
      {error ? <section className="panel"><p role="alert">{error}</p><button type="button" className="secondaryButton" onClick={() => void load()}>Reload functions</button></section> : null}
      {notice ? <p role="status">{notice}</p> : null}
      {editing !== null && canEdit ? <form className="panel stack" onSubmit={(event) => void save(event)}>
        <h2>{editing ? "Edit function" : "Add a function"}</h2>
        <div className="grid twoColumns">
          <label className="formField">Name<input value={draft.name} required maxLength={160} onChange={(event) => setDraft({ ...draft, name: event.target.value })} /></label>
          <label className="formField">Function type<input value={draft.function_type} placeholder="Introduction, ceremony or reception" required maxLength={80} onChange={(event) => setDraft({ ...draft, function_type: event.target.value })} /></label>
          <label className="formField">Venue<input value={draft.venue ?? ""} maxLength={240} onChange={(event) => setDraft({ ...draft, venue: event.target.value || null })} /></label>
          <label className="formField">Date (if the time is not settled)<input type="date" disabled={Boolean(draft.starts_at)} value={draft.starts_at ? localTime(draft.starts_at).slice(0, 10) : draft.event_date ?? ""} onChange={(event) => setDraft({ ...draft, event_date: event.target.value || null })} /></label>
          <label className="formField">Starts (East Africa Time)<input type="datetime-local" value={localTime(draft.starts_at)} onChange={(event) => setDraft({ ...draft, starts_at: event.target.value ? `${event.target.value}:00+03:00` : null })} /></label>
          <label className="formField">Ends (East Africa Time)<input type="datetime-local" value={localTime(draft.ends_at)} onChange={(event) => setDraft({ ...draft, ends_at: event.target.value ? `${event.target.value}:00+03:00` : null })} /></label>
          <label className="formField">Display order<input type="number" min={0} max={10000} value={draft.position} onChange={(event) => setDraft({ ...draft, position: Number(event.target.value) })} /></label>
        </div>
        <div className="buttonRow"><button className="primaryButton" type="submit" disabled={busy}>Save function</button><button className="secondaryButton" type="button" disabled={busy} onClick={() => setEditing(null)}>Cancel</button></div>
      </form> : null}
      {counts ? <p>{counts.unique_guests} unique {counts.unique_guests === 1 ? "guest" : "guests"} across the event</p> : null}
      {!items && !error ? <p role="status">Loading functions…</p> : null}
      {items?.length === 0 ? <section className="panel"><h2>No functions yet</h2><p>Add your first celebration to plan its venue, time and guest list.</p></section> : null}
      <section className="grid twoColumns">
        {items?.map((item) => {
          const results = counts?.functions[item.id];
          return <article className="panel stack" key={item.id}>
            <div><p className="eyebrow">{item.function_type}</p><h2>{item.name}</h2>
              <p>{item.starts_at ? `${formatFunctionTime(item.starts_at)} EAT` : item.event_date ? formatDate(item.event_date) : "Date to be confirmed"}{item.venue ? ` · ${item.venue}` : ""}</p>
              {counts ? <p>{(results?.PENDING ?? 0) + (results?.ATTENDING ?? 0) + (results?.DECLINED ?? 0)} invited · {results?.ATTENDING ?? 0} attending · {results?.DECLINED ?? 0} declined · {results?.PENDING ?? 0} awaiting RSVP</p> : null}
            </div>
            <div className="buttonRow">
              <Link className="secondaryButton" href={`/timeline?project=${project.id}&function=${item.id}`}>Programme</Link>
              <Link className="secondaryButton" href={`/tasks?project=${project.id}&function=${item.id}`}>Checklist</Link>
              {["FULL_ACCESS", "SUMMARY_ACCESS"].includes(project.budget_visibility_mode ?? "") ? <Link className="secondaryButton" href={`/budget?project=${project.id}&function=${item.id}`}>Budget</Link> : null}
              {canManageGuests ? <button className="secondaryButton" type="button" aria-expanded={active?.id === item.id} onClick={() => setSelected(active?.id === item.id ? "" : item.id)}>{active?.id === item.id ? "Close guest list" : "Manage function guests"}</button> : null}
              {canEdit ? <button className="ghostButton" type="button" onClick={() => { const { id, ...details } = item; setDraft(details); setEditing(id); }}>Edit function</button> : null}
            </div>
          </article>;
        })}
      </section>
      {active && canManageGuests ? <FunctionGuests key={active.id} root={root} item={active} onChange={loadCounts} /> : null}
    </>
  );
}

export function EventFunctionsPage() {
  const { project, projects, state, message, selectProject, reload } = useActiveProject();
  if (state !== "ready" || !project) return <EventWorkspaceGuard state={state} message={message} projects={projects} onSelect={selectProject} onCreated={() => void reload()} />;
  return <FunctionWorkspace key={project.id} project={project} />;
}
