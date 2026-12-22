"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { apiGet } from "../lib/api";
import { clearSession, consumeSessionNotice, getSessionUser, subscribeToAuthChanges } from "../lib/session";
import type { AuthUser, BillingOverview } from "../lib/types";
import { Icon } from "./Icon";

export function AuthNav() {
  const router = useRouter();
  const [user, setUser] = useState<AuthUser | null>(null);
  const [notice, setNotice] = useState("");
  const [isAdmin, setIsAdmin] = useState(false);
  const [isReady, setIsReady] = useState(false);
  const [billingEnabled, setBillingEnabled] = useState<boolean | null>(null);
  const [menuOpen, setMenuOpen] = useState(false);
  const drawer = useRef<HTMLDialogElement>(null);
  const closeMenu = () => drawer.current?.close();

  useEffect(() => {
    const sync = (detail?: { message?: string }) => {
      const nextUser = getSessionUser();
      setUser(nextUser);
      setIsReady(true);
      setNotice(nextUser ? "" : detail?.message || consumeSessionNotice());
      setIsAdmin(false);
      setBillingEnabled(null);
      if (!nextUser) {
        return;
      }
      void apiGet<BillingOverview>("/billing/subscription")
        .then((overview) => setBillingEnabled(overview.billing_enabled))
        .catch(() => setBillingEnabled(false));
      void apiGet("/admin/me")
        .then(() => setIsAdmin(true))
        .catch(() => setIsAdmin(false));
    };
    sync();
    return subscribeToAuthChanges(sync);
  }, []);

  return (
    <div className="globalNavigation">
        {notice ? <span className="sessionNotice" role="status">{notice}</span> : null}
        <button className="ghostButton globalMenuToggle" type="button" aria-expanded={menuOpen} aria-controls="global-navigation" onClick={() => {
          drawer.current?.showModal();
          setMenuOpen(true);
        }}>
          <Icon name="menu" size={18} />
          <span>Menu</span>
        </button>
      <dialog className="globalNavDrawer" id="global-navigation" aria-labelledby="global-navigation-title" ref={drawer} onClose={() => setMenuOpen(false)} onClick={(event) => {
        if (event.target === event.currentTarget) closeMenu();
      }}>
        <div className="globalNavDrawerBody">
          <div className="globalNavDrawerHeader">
            <strong id="global-navigation-title">Navigation</strong>
            <button className="ghostButton" type="button" onClick={closeMenu}><Icon name="x" size={18} /> Close</button>
          </div>
          <nav className="globalNavLinks" aria-label={user ? "Account navigation" : "Public navigation"}>
            {!isReady ? <span role="status">Checking session…</span> : user ? <>
              <Link href="/" onClick={closeMenu}>Dashboard</Link>
              <Link href="/#events" onClick={closeMenu}>My Events</Link>
              {billingEnabled === true ? <Link href="/packages" onClick={closeMenu}>Packages</Link> : null}
              {billingEnabled === true ? <Link href="/billing" onClick={closeMenu}>Billing</Link> : null}
              {user.account_type === "SERVICE_PROVIDER" ? <Link href="/vendor-portal" onClick={closeMenu}>Provider dashboard</Link> : <Link href="/vendor-marketplace" onClick={closeMenu}>Marketplace</Link>}
              <Link href="/account" onClick={closeMenu}>Account</Link>
              {isAdmin ? <Link href="/admin" onClick={closeMenu}>Team area</Link> : null}
              <button className="navButton" type="button" onClick={() => {
                clearSession();
                closeMenu();
                router.replace("/");
              }}><Icon name="log-out" size={17} /> Sign out</button>
            </> : <>
              <Link href="/" onClick={closeMenu}>Home</Link>
              <Link href="/services" onClick={closeMenu}>Services</Link>
              <Link href="/vendor-marketplace" onClick={closeMenu}>Marketplace</Link>
              <Link href="/packages" onClick={closeMenu}>Packages</Link>
              <Link href="/about" onClick={closeMenu}>About</Link>
              <Link href="/register" onClick={closeMenu}>Create account</Link>
              <Link className="navCta" href="/login" onClick={closeMenu}>Sign in</Link>
            </>}
          </nav>
        </div>
      </dialog>
    </div>
  );
}
