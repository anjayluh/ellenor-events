"use client";

import Link from "next/link";
import { FormEvent, useEffect, useMemo, useState } from "react";
import { BudgetPreview } from "./BudgetPreview";
import { apiGet, apiPatch, apiPost } from "../lib/api";
import { formatDate } from "../lib/customer-display";
import { formatFunctionTime, type EventFunction } from "../lib/event-functions";
import type { BudgetItemSummary, CommunicationSummary, DocumentSummary, Meeting, MeetingSummary, Project, ProjectRole, TimelineSummary } from "../lib/types";
import { WorkspaceDataState } from "./WorkspaceDataState";

const EVENT_ADMIN_ROLES: ProjectRole[] = ["OWNER", "PARTNER", "COMMITTEE_CHAIR"];
const EVENT_ARCHIVE_ROLES: ProjectRole[] = ["OWNER", "PARTNER"];
const COORDINATOR_ROLES: ProjectRole[] = ["OWNER", "PARTNER", "COMMITTEE_CHAIR", "COMMITTEE_MEMBER"];

type Task = { id: string; title: string; status: string; due_date?: string | null; is_overdue?: boolean; is_due_soon?: boolean };
type Vendor = { id: string; name: string; category: string; status: string; financial_summary?: { outstanding_total?: string | number | null } | null };
type Member = { id: string; role: ProjectRole };
type GuestInviteSummary = { total: number; invitation_sent: number; attending: number; not_attending: number; pending_rsvp: number; opened: number; responded: number; invitations_opened: number; rsvp_responses: number };
type InviteAnalytics = { pending: number; accepted: number; expired: number; cancelled: number; total_sent: number; total_opened: number };
type TaskSummary = { total: number; todo: number; in_progress: number; completed: number; cancelled: number; overdue: number; due_today: number; due_soon: number; high_priority_outstanding: number; completion_percentage: number; my_tasks: number };
type EventOverviewData = {
  budget: BudgetItemSummary | null;
  guestSummary: GuestInviteSummary | null;
  functions: EventFunction[] | null;
  inviteAnalytics: InviteAnalytics | null;
  taskSummary: TaskSummary | null;
  timelineSummary: TimelineSummary | null;
  communicationSummary: CommunicationSummary | null;
  documentSummary: DocumentSummary | null;
  meetings: Meeting[];
  meetingSummary: MeetingSummary | null;
  members: Member[];
  tasks: Task[];
  vendors: Vendor[];
};

const emptyOverviewData: EventOverviewData = {
  budget: null,
  guestSummary: null,
  functions: null,
  inviteAnalytics: null,
  taskSummary: null,
  timelineSummary: null,
  communicationSummary: null,
  documentSummary: null,
  meetings: [],
  meetingSummary: null,
  members: [],
  tasks: [],
  vendors: []
};

async function safeGet<T>(path: string, fallback: T): Promise<T> {
  try {
    return await apiGet<T>(path);
  } catch {
    return fallback;
  }
}

function titleCase(value: string) {
  return value.replaceAll("_", " ").replace(/\b\w/g, (character) => character.toUpperCase());
}

function formatMoney(value?: number | string | null) {
  if (value == null) return "Not set";
  const parsed = Number(value);
  return new Intl.NumberFormat("en-UG", { style: "currency", currency: "UGX", maximumFractionDigits: 0 }).format(Number.isFinite(parsed) ? parsed : 0);
}

function formatSize(bytes: number) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${Math.round(bytes / 1024)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function isOverdue(task: Task) {
  if (!task.due_date || task.status === "DONE") return false;
  const dueDate = new Date(`${task.due_date}T23:59:59`);
  return dueDate.getTime() < Date.now();
}

function hasPermission(role: ProjectRole, permissions: string[], allowedRoles: ProjectRole[], permission?: string) {
  return allowedRoles.includes(role) || Boolean(permission && permissions.includes(permission));
}

export function EventDashboard({ project }: { project: Project }) {
  const [currentProject, setCurrentProject] = useState(project);
  const [overviewData, setOverviewData] = useState<EventOverviewData>(emptyOverviewData);
  const [overviewProjectId, setOverviewProjectId] = useState<string | null>(null);
  const [title, setTitle] = useState(project.title);
  const [eventDate, setEventDate] = useState(project.event_date ?? "");
  const [message, setMessage] = useState("Event owners and leads can keep the core event details up to date.");
  const [processing, setProcessing] = useState<string | null>(null);
  const role = currentProject.role ?? "FAMILY_VIEWER";
  const visibility = currentProject.budget_visibility_mode ?? "NO_ACCESS";
  const permissions = currentProject.permissions ?? [];
  const canEditEvent = EVENT_ADMIN_ROLES.includes(role);
  const canArchiveEvent = EVENT_ARCHIVE_ROLES.includes(role);
  const canCoordinate = COORDINATOR_ROLES.includes(role);
  const canManageTeam = hasPermission(role, permissions, EVENT_ADMIN_ROLES, "committee.manage");
  const canManageGuests = hasPermission(role, permissions, EVENT_ADMIN_ROLES, "guest_invites.manage");
  const canManageVendors = hasPermission(role, permissions, EVENT_ADMIN_ROLES, "vendors.manage");
  const canEditBudget = hasPermission(role, permissions, ["OWNER", "PARTNER"], "budget.edit");
  const canManageDocuments = hasPermission(role, permissions, EVENT_ADMIN_ROLES, "documents.manage");
  const titleError = title && title.trim().length < 4 ? "Event title must be at least 4 characters." : "";
  const eventChanged = title.trim() !== currentProject.title || (eventDate || null) !== currentProject.event_date;
  const canSave = canEditEvent && eventChanged && title.trim().length >= 4 && !titleError;

  useEffect(() => {
    let isMounted = true;
    const projectId = currentProject.id;
    async function loadOverview() {
      const [budget, guestSummary, inviteAnalytics, taskSummary, timelineSummary, communicationSummary, documentSummary, meetings, meetingSummary, members, tasks, vendors, functions] = await Promise.all([
        safeGet<BudgetItemSummary | null>(`/projects/${projectId}/budget/summary`, null),
        safeGet<GuestInviteSummary | null>(`/projects/${projectId}/guests/summary`, null),
        safeGet<InviteAnalytics | null>(`/invites/projects/${projectId}/analytics`, null),
        safeGet<TaskSummary | null>(`/projects/${projectId}/tasks/summary`, null),
        safeGet<TimelineSummary | null>(`/projects/${projectId}/timeline/summary`, null),
        safeGet<CommunicationSummary | null>(`/projects/${projectId}/communications/summary`, null),
        safeGet<DocumentSummary | null>(`/projects/${projectId}/documents/summary`, null),
        safeGet<Meeting[]>(`/projects/${projectId}/meetings`, []),
        safeGet<MeetingSummary | null>(`/projects/${projectId}/meetings/summary`, null),
        safeGet<Member[]>(`/projects/${projectId}/members`, []),
        safeGet<Task[]>(`/projects/${projectId}/tasks`, []),
        safeGet<Vendor[]>(`/projects/${projectId}/vendors`, []),
        safeGet<EventFunction[] | null>(`/projects/${projectId}/functions`, null),
      ]);
      if (isMounted) {
        setOverviewData({ budget, guestSummary, inviteAnalytics, taskSummary, timelineSummary, communicationSummary, documentSummary, meetings, meetingSummary, members, tasks, vendors, functions });
        setOverviewProjectId(projectId);
      }
    }
    void loadOverview();
    return () => {
      isMounted = false;
    };
  }, [currentProject.id]);

  const upcomingMeetings = useMemo(() => overviewData.meetings.filter((meeting) => new Date(meeting.start_at ?? meeting.scheduled_time).getTime() >= Date.now()).slice(0, 3), [overviewData.meetings]);
  const overdueTasks = overviewData.tasks.filter(isOverdue);
  const confirmedVendorStatuses = ["BOOKED", "CONFIRMED", "COMPLETED"];
  const vendorsNeedingDecision = overviewData.vendors.filter((vendor) => !confirmedVendorStatuses.includes(vendor.status));
  const confirmedVendors = overviewData.vendors.filter((vendor) => confirmedVendorStatuses.includes(vendor.status));
  const vendorOutstandingBalance = overviewData.vendors.reduce((total, vendor) => total + Number(vendor.financial_summary?.outstanding_total ?? 0), 0);
  const budgetBalance = overviewData.budget ? Number(overviewData.budget.total_outstanding ?? 0) : null;
  const dashboardTimelineItem = overviewData.timelineSummary?.current_item ?? overviewData.timelineSummary?.next_item ?? null;
  const eatToday = new Date(Date.now() + 3 * 60 * 60 * 1000).toISOString().slice(0, 10);
  const nextFunction = (overviewData.functions ?? [])
    .flatMap((item) => {
      const time = item.starts_at ? Date.parse(item.starts_at) : item.event_date ? Date.parse(`${item.event_date}T00:00:00+03:00`) : NaN;
      return (item.starts_at ? time >= Date.now() : Boolean(item.event_date && item.event_date >= eatToday)) ? [{ item, time }] : [];
    })
    .sort((first, second) => first.time - second.time)[0]?.item;
  const guestRsvpResponses = overviewData.guestSummary?.rsvp_responses ?? overviewData.guestSummary?.responded ?? 0;
  const guestRsvpProgress = overviewData.guestSummary?.total ? Math.round((guestRsvpResponses / overviewData.guestSummary.total) * 100) : 0;
  const planningAreas = [
    { label: "Guests", hasData: Boolean(overviewData.guestSummary?.total) },
    { label: "Vendors", hasData: overviewData.vendors.length > 0 },
    { label: "Tasks", hasData: overviewData.tasks.length > 0 },
    { label: "Timeline", hasData: Boolean(overviewData.timelineSummary?.total) },
    { label: "Budget", hasData: Boolean((overviewData.budget?.total_items ?? 0) > 0) },
    { label: "Meetings", hasData: Boolean(overviewData.meetingSummary?.total || overviewData.meetings.length) },
    { label: "Team", hasData: overviewData.members.length > 0 || Boolean(overviewData.inviteAnalytics?.pending || overviewData.inviteAnalytics?.accepted) }
    ,{ label: "Communications", hasData: Boolean(overviewData.communicationSummary?.total_active) }
    ,{ label: "Documents", hasData: Boolean(overviewData.documentSummary?.active) }
  ];
  const activePlanningAreas = planningAreas.filter((area) => area.hasData);
  const attentionItems = [
    ...overdueTasks.slice(0, 2).map((task) => ({ title: task.title, detail: `Task overdue since ${formatDate(task.due_date)}`, href: `/tasks?project=${currentProject.id}` })),
    ...(overviewData.taskSummary?.due_today ? [{ title: `${overviewData.taskSummary.due_today} task${overviewData.taskSummary.due_today === 1 ? "" : "s"} due today`, detail: "Review today’s event planning responsibilities.", href: `/tasks?project=${currentProject.id}` }] : []),
    ...(overviewData.taskSummary?.high_priority_outstanding ? [{ title: `${overviewData.taskSummary.high_priority_outstanding} high-priority task${overviewData.taskSummary.high_priority_outstanding === 1 ? "" : "s"} open`, detail: "Resolve the most important planning actions first.", href: `/tasks?project=${currentProject.id}` }] : []),
    ...upcomingMeetings.slice(0, 2).map((meeting) => ({ title: meeting.title, detail: `Meeting on ${formatDate(meeting.start_at ?? meeting.scheduled_time)}`, href: `/meetings?project=${currentProject.id}` })),
    ...(overviewData.timelineSummary?.current_item ? [{ title: `Now: ${overviewData.timelineSummary.current_item.title}`, detail: `${formatDate(overviewData.timelineSummary.current_item.start_at)} · ${overviewData.timelineSummary.current_item.location ?? "Location to be confirmed"}`, href: `/timeline?project=${currentProject.id}` }] : []),
    ...(overviewData.timelineSummary?.next_item ? [{ title: `Next up: ${overviewData.timelineSummary.next_item.title}`, detail: `${formatDate(overviewData.timelineSummary.next_item.start_at)} · ${overviewData.timelineSummary.next_item.location ?? "Location to be confirmed"}`, href: `/timeline?project=${currentProject.id}` }] : []),
    ...(overviewData.timelineSummary?.conflicts ? [{ title: `${overviewData.timelineSummary.conflicts} schedule conflict${overviewData.timelineSummary.conflicts === 1 ? "" : "s"}`, detail: "Review overlapping timeline items.", href: `/timeline?project=${currentProject.id}` }] : []),
    ...(overviewData.guestSummary && overviewData.guestSummary.pending_rsvp > 0 ? [{ title: `${overviewData.guestSummary.pending_rsvp} guest response${overviewData.guestSummary.pending_rsvp === 1 ? "" : "s"} pending`, detail: "Review invitation responses.", href: `/guests?project=${currentProject.id}` }] : []),
    ...(overviewData.communicationSummary?.unread_count ? [{ title: `${overviewData.communicationSummary.unread_count} unread communication${overviewData.communicationSummary.unread_count === 1 ? "" : "s"}`, detail: "Review the latest event updates.", href: `/communications?project=${currentProject.id}` }] : []),
    ...(vendorsNeedingDecision.length ? [{ title: `${vendorsNeedingDecision.length} vendor decision${vendorsNeedingDecision.length === 1 ? "" : "s"} open`, detail: "Review providers not yet confirmed.", href: `/vendors?project=${currentProject.id}` }] : []),
    ...(vendorOutstandingBalance > 0 ? [{ title: `${formatMoney(vendorOutstandingBalance)} outstanding with vendors`, detail: "Review vendor deposits and balances.", href: `/vendors?project=${currentProject.id}` }] : []),
            ...(budgetBalance && budgetBalance > 0 ? [{ title: `${formatMoney(budgetBalance)} still awaiting payment`, detail: "Review budget deposits and balances.", href: `/budget?project=${currentProject.id}` }] : [])
    ,...(overviewData.documentSummary?.active ? [{ title: `${overviewData.documentSummary.active} event file${overviewData.documentSummary.active === 1 ? "" : "s"} available`, detail: "Keep the latest planning documents together.", href: `/documents?project=${currentProject.id}` }] : [])
  ].slice(0, 5);

  async function updateEvent(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!canSave || processing) return;
    setProcessing("event-update");
    setMessage("Saving event details...");
    try {
      const updatedProject = await apiPatch<Project, { title: string; event_date?: string | null }>(`/projects/${currentProject.id}`, {
        title: title.trim(),
        event_date: eventDate || null
      });
      setCurrentProject(updatedProject);
      setTitle(updatedProject.title);
      setEventDate(updatedProject.event_date ?? "");
      setMessage("Event details updated.");
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Could not update event.");
    } finally {
      setProcessing(null);
    }
  }

  async function archiveOrRestoreEvent(action: "archive" | "restore") {
    if (!canArchiveEvent || processing) return;
    const prompt = action === "archive" ? "Archive this event? It will leave active planning but keep history." : "Restore this event to active planning?";
    if (!window.confirm(prompt)) return;
    setProcessing(`event-${action}`);
    setMessage(action === "archive" ? "Archiving event..." : "Restoring event...");
    try {
      const updatedProject = await apiPost<Project, Record<string, never>>(`/projects/${currentProject.id}/${action}`, {});
      setCurrentProject(updatedProject);
      setTitle(updatedProject.title);
      setEventDate(updatedProject.event_date ?? "");
      setMessage(action === "archive" ? "Event archived. History is preserved." : "Event restored.");
    } catch (error) {
      setMessage(error instanceof Error ? error.message : `Could not ${action} event.`);
    } finally {
      setProcessing(null);
    }
  }

  if (overviewProjectId !== currentProject.id) return <WorkspaceDataState />;

  return (
    <>
      <section className="hero compact eventHero">
        <div>
          <p className="eyebrow">{titleCase(currentProject.type)} workspace</p>
          <h1>{currentProject.title}</h1>
          <div className="eventHeroMeta">
            <span>{currentProject.event_date ? formatDate(currentProject.event_date) : "Date to be confirmed"}</span>
            <span>{currentProject.status === "archived" ? "Archived" : "Active planning"}</span>
            <span>{titleCase(role)}</span>
          </div>
          <p>See your event’s progress and open the planning tools below.</p>
        </div>
        <div className="eventHeroActions">
          {canEditEvent ? <a className="secondaryButton" data-icon="✎" href="#event-details">Edit event</a> : null}
          <Link className="primaryButton" data-icon="→" href={`/timeline?project=${currentProject.id}`}>View timeline</Link>
        </div>
      </section>

      <section className="grid fourColumns eventMetricGrid" id="overview">
        <article className="metric eventMetric">
          <span>Guests</span>
          <strong>{overviewData.guestSummary ? overviewData.guestSummary.total : "—"}</strong>
          <p>{overviewData.guestSummary ? `${overviewData.guestSummary.invitation_sent} sent · ${guestRsvpResponses} responded` : "Guest invitations will appear once added."}</p>
        </article>
        <article className="metric eventMetric">
          <span>Vendors</span>
          <strong>{overviewData.vendors.length}</strong>
          <p>{overviewData.vendors.length ? `${confirmedVendors.length} confirmed · ${vendorsNeedingDecision.length} needing attention` : "Vendor options will appear once added."}</p>
        </article>
        <article className="metric eventMetric">
          <span>Tasks</span>
          <strong>{overviewData.tasks.length}</strong>
          <p>{overviewData.taskSummary ? `${overviewData.taskSummary.in_progress} in progress · ${overviewData.taskSummary.overdue} overdue` : "Planning tasks will appear once added."}</p>
        </article>
        <article className="metric eventMetric">
          <span>Budget</span>
          <strong className="metricMoney">{budgetBalance == null ? "—" : formatMoney(budgetBalance)}</strong>
          <p>{overviewData.budget ? `Planned ${formatMoney(overviewData.budget.total_planned)} · ${overviewData.budget.paid_percentage}% paid` : "Budget details depend on your access."}</p>
        </article>
      </section>

      <section className="grid twoColumns">
        <article className="panel resourceCard overviewPanel">
          <p className="eyebrow">Overview</p>
          <h2>Coordination snapshot</h2>
          <p>Status: {currentProject.status === "archived" ? "Archived — no longer in active planning" : "Active planning"}</p>
          <div className="planningAreaList">
            {planningAreas.map((area) => (
              <span className={area.hasData ? "badge successBadge" : "badge softBadge"} key={area.label}>{area.hasData ? "✓" : "•"} {area.label}</span>
            ))}
          </div>
          {overviewData.guestSummary ? (
            <div>
              <p className="helperText">Event-wide RSVP completion (function responses are tracked separately)</p>
              <div className="progressTrack" aria-label="Guest RSVP completion"><div className="progressFill" style={{ width: `${guestRsvpProgress}%` }} /></div>
              <p>{overviewData.guestSummary.attending} attending · {overviewData.guestSummary.pending_rsvp} pending · {guestRsvpProgress}% responded</p>
            </div>
          ) : null}
          {overviewData.taskSummary ? (
            <div>
              <p className="helperText">Task completion</p>
              <div className="progressTrack" aria-label="Task completion"><div className="progressFill" style={{ width: `${overviewData.taskSummary.completion_percentage}%` }} /></div>
              <p>{overviewData.taskSummary.completed} complete · {overviewData.taskSummary.due_today} due today · {overviewData.taskSummary.high_priority_outstanding} high priority</p>
            </div>
          ) : null}
          {overviewData.timelineSummary ? (
            <div>
              <p className="helperText">Event timeline</p>
              {dashboardTimelineItem ? (
                <p><strong>Next up:</strong> {dashboardTimelineItem.title} · {formatDate(dashboardTimelineItem.start_at)}</p>
              ) : <p>No current or upcoming schedule item yet.</p>}
              <p>{overviewData.timelineSummary.today} today · {overviewData.timelineSummary.upcoming} upcoming · {overviewData.timelineSummary.conflicts} conflicts</p>
            </div>
          ) : null}
          {activePlanningAreas.length ? (
            <p>{activePlanningAreas.length} planning area{activePlanningAreas.length === 1 ? " contains" : "s contain"} real event activity.</p>
          ) : (
            <p>Start adding your planning items to track progress here. No percentage is shown until there is enough real planning data.</p>
          )}
          <div className="quickActionGrid">
            <Link className="ghostButton" data-icon="↗" href={`/meetings?project=${currentProject.id}`}>Meetings</Link>
            {canEditBudget || visibility !== "NO_ACCESS" ? <Link className="ghostButton" data-icon="↗" href={`/budget?project=${currentProject.id}`}>{canEditBudget ? "Manage budget" : "View budget"}</Link> : null}
            {canManageGuests ? <Link className="ghostButton" data-icon="↗" href={`/guests?project=${currentProject.id}`}>Manage Guests</Link> : null}
            <Link className="ghostButton" data-icon="↗" href={`/functions?project=${currentProject.id}`}>View Event Functions</Link>
            {canManageVendors ? <Link className="ghostButton" data-icon="↗" href={`/vendors?project=${currentProject.id}`}>Manage Vendors</Link> : null}
            {canCoordinate ? <Link className="ghostButton" data-icon="↗" href={`/tasks?project=${currentProject.id}`}>Manage Tasks</Link> : null}
            <Link className="ghostButton" data-icon="↗" href={`/timeline?project=${currentProject.id}`}>View Timeline</Link>
            <Link className="ghostButton" data-icon="↗" href={`/communications?project=${currentProject.id}`}>Communications</Link>
            {canManageTeam ? <Link className="ghostButton" data-icon="↗" href={`/invites?project=${currentProject.id}`}>Members</Link> : null}
            <Link className="ghostButton" data-icon="↗" href={`/documents?project=${currentProject.id}`}>{canManageDocuments ? "Manage Documents" : "View Documents"}</Link>
            <Link className="ghostButton" data-icon="↗" href={`/reports?project=${currentProject.id}`}>View Reports</Link>
          </div>
        </article>

        <article className="panel resourceCard attentionPanel">
          <p className="eyebrow">Needs attention</p>
          <h2>Upcoming and open items</h2>
          {nextFunction ? <Link className="attentionItem" href={`/functions?project=${currentProject.id}&function=${nextFunction.id}`}>
            <strong>Next function: {nextFunction.name}</strong>
            <span>{nextFunction.starts_at ? `${formatFunctionTime(nextFunction.starts_at)} EAT` : formatDate(nextFunction.event_date)}{nextFunction.venue ? ` · ${nextFunction.venue}` : ""}</span>
          </Link> : overviewData.functions?.length === 0 && canEditEvent ? <p><Link href={`/functions?project=${currentProject.id}`}>Add your first function</Link> to see it here.</p> : null}
          {attentionItems.length ? (
            <div className="attentionList">
              {attentionItems.map((item) => (
                <Link className="attentionItem" href={item.href} key={`${item.href}-${item.title}`}>
                  <strong>{item.title}</strong>
                  <span>{item.detail}</span>
                </Link>
              ))}
            </div>
          ) : (
            <p>No urgent planning items are visible yet. Upcoming meetings, overdue tasks, pending guests, vendor decisions, and payment balances will appear here when those records exist.</p>
          )}
        </article>
      </section>

      <section className="panel resourceCard communicationDashboardCard">
        <div className="sectionHeaderRow"><div><p className="eyebrow">Communications</p><h2>Recent event updates</h2></div><Link className="ghostButton" data-icon="↗" href={`/communications?project=${currentProject.id}`}>Open communications</Link></div>
        {overviewData.communicationSummary?.recent.length ? <div className="attentionList">{overviewData.communicationSummary.recent.slice(0, 3).map((item) => <Link className="attentionItem" href={`/communications?project=${currentProject.id}`} key={item.id}><strong>{item.title}</strong><span>{item.is_read ? "Read" : "Unread"} · {item.priority.toLowerCase()} · {formatDate(item.created_at)}</span></Link>)}</div> : <p>No event updates yet. Communications shared with this event will appear here.</p>}
      </section>

      <section className="panel resourceCard communicationDashboardCard">
        <div className="sectionHeaderRow"><div><p className="eyebrow">Meetings</p><h2>Keep the planning team aligned</h2></div><Link className="ghostButton" data-icon="↗" href={`/meetings?project=${currentProject.id}`}>View meetings</Link></div>
        {overviewData.meetingSummary?.next_item ? <div className="attentionList"><Link className="attentionItem" href={`/meetings?project=${currentProject.id}`}><strong>Next: {overviewData.meetingSummary.next_item.title}</strong><span>{formatDate(overviewData.meetingSummary.next_item.start_at ?? overviewData.meetingSummary.next_item.scheduled_time)}{overviewData.meetingSummary.next_item.location ? ` · ${overviewData.meetingSummary.next_item.location}` : ""}</span></Link></div> : <p>No upcoming meetings yet. Add a planning touchpoint when the team is ready.</p>}
        {overviewData.meetingSummary ? <p>{overviewData.meetingSummary.today} today · {overviewData.meetingSummary.upcoming} upcoming · {overviewData.meetingSummary.completed} completed · {overviewData.meetingSummary.conflicts} conflicts</p> : null}
      </section>

      <section className="panel resourceCard communicationDashboardCard">
        <div className="sectionHeaderRow"><div><p className="eyebrow">Documents &amp; Files</p><h2>Keep the important details close</h2></div><Link className="ghostButton" data-icon="↗" href={`/documents?project=${currentProject.id}`}>{canManageDocuments ? "Manage documents" : "View documents"}</Link></div>
        {overviewData.documentSummary ? <p>{overviewData.documentSummary.active} active file{overviewData.documentSummary.active === 1 ? "" : "s"} · {overviewData.documentSummary.archived} archived · {formatSize(overviewData.documentSummary.total_size_bytes)} stored privately.</p> : <p>Event agreements, invitations, receipts, and planning files will appear here.</p>}
      </section>

      <section className="grid twoColumns">
        <BudgetPreview visibility={visibility} />
        <article className="panel actionPanel resourceCard" id="event-details">
          <p className="eyebrow">Event details</p>
          <h2>Edit this event</h2>
          {canEditEvent ? (
            <form className="stack" onSubmit={updateEvent}>
              <label className="formField">
                Event title
                <input value={title} onChange={(event) => setTitle(event.target.value)} aria-invalid={Boolean(titleError)} />
                <span className="helperText">At least 4 characters; visible to invited members.</span>
                {titleError ? <span className="errorText">{titleError}</span> : null}
              </label>
              <label className="formField">
                Event date
                <input value={eventDate} onChange={(event) => setEventDate(event.target.value)} type="date" />
                <span className="helperText">Optional. Leave blank if the ceremony date is not confirmed.</span>
              </label>
              <div className="buttonRow">
                <button className="primaryButton" data-icon="✓" disabled={!canSave || processing === "event-update"} type="submit">{processing === "event-update" ? "Saving..." : "Save event"}</button>
                {canArchiveEvent ? (
                  <button className="ghostButton danger" data-icon={currentProject.status === "archived" ? "↻" : "↓"} disabled={Boolean(processing)} type="button" onClick={() => void archiveOrRestoreEvent(currentProject.status === "archived" ? "restore" : "archive")}>
                    {processing === "event-archive" ? "Archiving..." : processing === "event-restore" ? "Restoring..." : currentProject.status === "archived" ? "Restore event" : "Archive event"}
                  </button>
                ) : null}
              </div>
            </form>
          ) : <p>You can view this event, but editing event details is not enabled for your account.</p>}
          <p>{message}</p>
        </article>
      </section>
    </>
  );
}
