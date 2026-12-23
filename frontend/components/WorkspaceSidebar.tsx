"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import type { ProjectRole } from "../lib/types";
import { useActiveProject } from "../lib/useActiveProject";
import { Icon, type IconName } from "./Icon";

type SidebarLink = { href: string; label: string; icon: IconName };

const planningLinks: SidebarLink[] = [
  { href: "functions", label: "Functions", icon: "calendar" },
  { href: "tasks", label: "Checklist", icon: "file" },
  { href: "timeline", label: "Timeline", icon: "calendar-days" },
  { href: "meetings", label: "Meetings", icon: "calendar" }
];

const peopleLinks: SidebarLink[] = [
  { href: "guests", label: "Guests & RSVPs", icon: "users" },
  { href: "invites", label: "Team access", icon: "users" },
  { href: "communications", label: "Communications", icon: "file" }
];

const resourceLinks: SidebarLink[] = [
  { href: "vendors", label: "Providers", icon: "users" },
  { href: "budget", label: "Budget", icon: "credit-card" },
  { href: "documents", label: "Documents", icon: "file" },
  { href: "reports", label: "Reports", icon: "file" }
];

function eventHref(projectId: string, href: string) {
  return href === "overview" ? `/events/${projectId}` : `/${href}?project=${projectId}`;
}

function canSee(link: SidebarLink, role: ProjectRole | undefined) {
  if (link.label === "Team access") return role === "OWNER" || role === "PARTNER" || role === "COMMITTEE_CHAIR";
  if (link.label === "Guests & RSVPs") return role !== "GUEST_VIEWER";
  if (link.label === "Providers" || link.label === "Budget") return role !== "GUEST_VIEWER";
  return true;
}

function NavItem({ link, active, onNavigate }: { link: SidebarLink; active: boolean; onNavigate: () => void }) {
  return <Link className={`sidebarLink${active ? " active" : ""}`} href={link.href} aria-current={active ? "page" : undefined} onClick={onNavigate}><Icon name={link.icon} size={17} /><span>{link.label}</span></Link>;
}

export function WorkspaceSidebar({ onNavigate }: { onNavigate: () => void }) {
  const pathname = usePathname();
  const router = useRouter();
  const { project, projects, selectProject } = useActiveProject();
  const projectId = project?.id;
  const eventLinks = projectId ? [...planningLinks, ...peopleLinks, ...resourceLinks].filter((link) => canSee(link, project?.role)) : [];

  if (!projects.length) return null;

  return (
    <nav aria-label="Event planning">
      {projects.length > 0 ? <label className="sidebarEventSelect">Active event<select value={projectId ?? ""} onChange={(event) => {
        const next = event.target.value;
        if (pathname.startsWith("/events/")) router.push(`/events/${next}`);
        else selectProject(next);
        onNavigate();
      }}>{!projectId ? <option value="" disabled>Choose an event</option> : null}{projects.map((item) => <option key={item.id} value={item.id}>{item.title}</option>)}</select></label> : null}
      {eventLinks.length > 0 ? <div className="sidebarEventArea"><span className="sidebarGroupLabel">Event planning</span><NavItem link={{ href: projectId ? `/events/${projectId}` : "/", label: "Overview", icon: "grid" }} active={pathname.startsWith("/events/")} onNavigate={onNavigate} /><span className="sidebarGroupLabel sidebarSubgroupLabel">Plan</span>{planningLinks.filter((link) => canSee(link, project?.role)).map((link) => <NavItem key={link.href} link={{ ...link, href: eventHref(projectId!, link.href) }} active={pathname === `/${link.href}`} onNavigate={onNavigate} />)}<span className="sidebarGroupLabel sidebarSubgroupLabel">People</span>{peopleLinks.filter((link) => canSee(link, project?.role)).map((link) => <NavItem key={link.href} link={{ ...link, href: eventHref(projectId!, link.href) }} active={pathname === `/${link.href}`} onNavigate={onNavigate} />)}<span className="sidebarGroupLabel sidebarSubgroupLabel">Resources</span>{resourceLinks.filter((link) => canSee(link, project?.role)).map((link) => <NavItem key={link.href} link={{ ...link, href: eventHref(projectId!, link.href) }} active={pathname === `/${link.href}`} onNavigate={onNavigate} />)}</div> : null}
    </nav>
  );
}
