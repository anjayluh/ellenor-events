"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useRef, useState, type ReactNode } from "react";
import { apiGet } from "../lib/api";
import { clearSession, consumeSessionNotice, getSessionUser, subscribeToAuthChanges } from "../lib/session";
import type { AuthUser, BillingOverview, CatalogPackage } from "../lib/types";
import { Icon } from "./Icon";
import { WorkspaceSidebar } from "./WorkspaceSidebar";

export function AuthNav({ brand }: { brand: ReactNode }) {
  const router = useRouter();
  const pathname = usePathname();
  const [user, setUser] = useState<AuthUser | null>(null);
  const [notice, setNotice] = useState("");
  const [isAdmin, setIsAdmin] = useState(false);
  const [isReady, setIsReady] = useState(false);
  const [billingEnabled, setBillingEnabled] = useState<boolean | null>(null);
  const [menuOpen, setMenuOpen] = useState(false);
  const [mobile, setMobile] = useState(false);
  const drawer = useRef<HTMLDialogElement>(null);
  const closeMenu = () => drawer.current?.close();

  useEffect(() => {
    const breakpoint = window.matchMedia("(max-width: 767px)");
    const sync = () => {
      setMobile(breakpoint.matches);
      setMenuOpen(false);
    };
    sync();
    breakpoint.addEventListener("change", sync);
    return () => breakpoint.removeEventListener("change", sync);
  }, []);

  useEffect(() => {
    let sequence = 0;
    const sync = (detail?: { message?: string }) => {
      const version = ++sequence;
      const nextUser = getSessionUser();
      setUser(nextUser);
      setIsReady(true);
      setNotice(nextUser ? "" : detail?.message || consumeSessionNotice());
      setIsAdmin(false);
      setBillingEnabled(null);
      if (!nextUser) {
        void apiGet<CatalogPackage[]>("/catalog/packages").then((packages) => {
          if (version === sequence) setBillingEnabled(packages.some((item) => item.billing_enabled));
        }).catch(() => {
          if (version === sequence) setBillingEnabled(false);
        });
        return;
      }
      void apiGet<BillingOverview>("/billing/subscription")
        .then((overview) => { if (version === sequence) setBillingEnabled(overview.billing_enabled); })
        .catch(() => { if (version === sequence) setBillingEnabled(false); });
      void apiGet("/admin/me")
        .then(() => { if (version === sequence) setIsAdmin(true); })
        .catch(() => { if (version === sequence) setIsAdmin(false); });
    };
    sync();
    const unsubscribe = subscribeToAuthChanges(sync);
    return () => { sequence += 1; unsubscribe(); };
  }, []);

  const current = (href: string) => pathname === href ? "page" : undefined;
  const navigation = (
        <>
          {notice ? <p className="helperText" role="status">{notice}</p> : null}
          {user && user.account_type !== "SERVICE_PROVIDER" ? <WorkspaceSidebar onNavigate={closeMenu} /> : null}
          <nav className="globalNavLinks" aria-label={user ? "Account navigation" : "Public navigation"}>
            <span className="sidebarGroupLabel">{user ? "Your workspace" : "Explore Ellenor"}</span>
            {!isReady ? <span role="status">Checking session…</span> : user ? <>
              <Link href="/" aria-current={current("/")} onClick={closeMenu}>Dashboard</Link>
              <Link href="/#events" onClick={closeMenu}>My Events</Link>
              {billingEnabled === true ? <Link href="/packages" onClick={closeMenu}>Packages</Link> : null}
              {billingEnabled === true ? <Link href="/billing" onClick={closeMenu}>Billing</Link> : null}
              {user.account_type === "SERVICE_PROVIDER" ? <Link href="/vendor-portal" onClick={closeMenu}>Provider dashboard</Link> : <Link href="/vendor-marketplace" onClick={closeMenu}>Marketplace</Link>}
              <Link href="/account" aria-current={current("/account")} onClick={closeMenu}>Account</Link>
              {isAdmin ? <Link href="/admin" onClick={closeMenu}>Team area</Link> : null}
              <button className="navButton" type="button" onClick={() => {
                clearSession();
                closeMenu();
                router.replace("/");
              }}><Icon name="log-out" size={17} /> Sign out</button>
            </> : <>
              <Link href="/" aria-current={current("/")} onClick={closeMenu}>Home</Link>
              <Link href="/services" aria-current={current("/services")} onClick={closeMenu}>Services</Link>
              <Link href="/vendor-marketplace" aria-current={current("/vendor-marketplace")} onClick={closeMenu}>Marketplace</Link>
              {billingEnabled === true ? <Link href="/packages" aria-current={current("/packages")} onClick={closeMenu}>Packages</Link> : null}
              <Link href="/about" aria-current={current("/about")} onClick={closeMenu}>About</Link>
              <Link href="/register" aria-current={current("/register")} onClick={closeMenu}>Create account</Link>
              <Link className="navCta" href="/login" aria-current={current("/login")} onClick={closeMenu}>Sign in</Link>
            </>}
          </nav>
        </>
  );

  return mobile ? (
    <header className="header mobileSiteHeader">
      <div className="headerInner">
        {brand}
        <button className="ghostButton globalMenuToggle" type="button" aria-expanded={menuOpen} aria-controls="global-navigation" onClick={() => {
          drawer.current?.showModal();
          setMenuOpen(true);
        }}><Icon name="menu" size={18} /> Menu</button>
      </div>
      <dialog className="globalNavDrawer" id="global-navigation" aria-labelledby="global-navigation-title" ref={drawer} onClose={() => setMenuOpen(false)} onClick={(event) => {
        if (event.target === event.currentTarget) closeMenu();
      }}>
        <div className="globalNavDrawerBody">
          <div className="globalNavDrawerHeader">
            <strong id="global-navigation-title">Navigation</strong>
            <button className="ghostButton" type="button" onClick={closeMenu}><Icon name="x" size={18} /> Close</button>
          </div>
          {navigation}
        </div>
      </dialog>
    </header>
  ) : (
    <aside className="desktopSiteSidebar" aria-label="Site sidebar">
      {brand}
      {navigation}
    </aside>
  );
}
