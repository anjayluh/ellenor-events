"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { getSessionUser, subscribeToAuthChanges } from "../lib/session";
import type { ProjectRole } from "../lib/types";
import { useActiveProject } from "../lib/useActiveProject";
import { Icon, type IconName } from "./Icon";
import { useEffect, useState } from "react";

type SidebarLink = { href: string; label: string; icon: IconName };

const globalLinks: SidebarLink[] = [
  { href: "/", label: "Dashboard", icon: "home" },
  { href: "/#events", label: "My events", icon: "calendar" },
  { href: "/vendor-marketplace", label: "Marketplace", icon: "users" },
  { href: "/account", label: "Account", icon: "settings" }
];

const planningLinks: SidebarLink[] = [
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

export function WorkspaceSidebar() {
  const pathname = usePathname();
  const { project, projects, selectProject } = useActiveProject();
  const [user, setUser] = useState(getSessionUser());
  const [open, setOpen] = useState(false);

  useEffect(() => subscribeToAuthChanges(() => setUser(getSessionUser())), []);

  if (!user) return null;

  const close = () => setOpen(false);
  const projectId = project?.id;
  const eventLinks = projectId ? [...planningLinks, ...peopleLinks, ...resourceLinks].filter((link) => canSee(link, project?.role)) : [];

  return (
    <>
      <button className="sidebarMobileToggle" type="button" aria-expanded={open} onClick={() => setOpen((value) => !value)}><Icon name={open ? "x" : "menu"} size={18} /> {open ? "Close workspace menu" : "Open workspace menu"}</button>
      <aside className={`workspaceSidebar${open ? " open" : ""}`} aria-label="Workspace navigation">
        <div className="sidebarSection sidebarIdentity">
          <span className="sidebarKicker">{user.account_type === "SERVICE_PROVIDER" ? "Provider workspace" : "Ellenor workspace"}</span>
          <strong>{user.name || user.email}</strong>
        </div>
        {user.account_type === "SERVICE_PROVIDER" ? (
          <div className="sidebarGroup"><span className="sidebarGroupLabel">Business</span><NavItem link={{ href: "/vendor-portal", label: "Provider home", icon: "grid" }} active={pathname === "/vendor-portal"} onNavigate={close} /><NavItem link={{ href: "/vendor-marketplace", label: "Marketplace", icon: "users" }} active={pathname.startsWith("/vendor-marketplace")} onNavigate={close} /><NavItem link={{ href: "/account", label: "Account", icon: "settings" }} active={pathname === "/account"} onNavigate={close} /></div>
        ) : (
          <>
            <div className="sidebarGroup"><span className="sidebarGroupLabel">Your space</span>{globalLinks.map((link) => <NavItem key={link.href} link={link} active={link.href === "/" ? pathname === "/" : pathname.startsWith(link.href.split("#")[0])} onNavigate={close} />)}</div>
            {projects.length > 0 ? <label className="sidebarEventSelect">Active event<select value={projectId ?? ""} onChange={(event) => { selectProject(event.target.value); close(); }}>{projects.map((item) => <option key={item.id} value={item.id}>{item.title}</option>)}</select></label> : null}
            {eventLinks.length > 0 ? <div className="sidebarEventArea"><span className="sidebarGroupLabel">Event planning</span><NavItem link={{ href: projectId ? `/events/${projectId}` : "/", label: "Overview", icon: "grid" }} active={pathname.startsWith("/events/")} onNavigate={close} /><span className="sidebarGroupLabel sidebarSubgroupLabel">Plan</span>{planningLinks.filter((link) => canSee(link, project?.role)).map((link) => <NavItem key={link.href} link={{ ...link, href: eventHref(projectId!, link.href) }} active={pathname === `/${link.href}`} onNavigate={close} />)}<span className="sidebarGroupLabel sidebarSubgroupLabel">People</span>{peopleLinks.filter((link) => canSee(link, project?.role)).map((link) => <NavItem key={link.href} link={{ ...link, href: eventHref(projectId!, link.href) }} active={pathname === `/${link.href}`} onNavigate={close} />)}<span className="sidebarGroupLabel sidebarSubgroupLabel">Resources</span>{resourceLinks.filter((link) => canSee(link, project?.role)).map((link) => <NavItem key={link.href} link={{ ...link, href: eventHref(projectId!, link.href) }} active={pathname === `/${link.href}`} onNavigate={close} />)}</div> : null}
          </>
        )}
        <p className="sidebarFooter">Elegant. Timeless. Intentional.</p>
      </aside>
    </>
  );
}
