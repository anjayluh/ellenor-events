"use client";

import { useEffect, useState } from "react";
import { apiGet } from "../lib/api";
import { getSessionUser, subscribeToAuthChanges } from "../lib/session";
import { CustomerDashboard } from "./CustomerDashboard";
import { StateBlock } from "./StateBlock";

export function RoleLanding() {
  const [user, setUser] = useState(getSessionUser());
  const [checkedPlatformAccess, setCheckedPlatformAccess] = useState(false);

  useEffect(() => subscribeToAuthChanges(() => {
    setUser(getSessionUser());
    setCheckedPlatformAccess(false);
  }), []);

  useEffect(() => {
    if (!user) {
      setCheckedPlatformAccess(true);
      return;
    }
    if (user.account_type === "SERVICE_PROVIDER") {
      window.location.replace("/vendor-portal");
      return;
    }
    let cancelled = false;
    void apiGet("/admin/me")
      .then(() => {
        if (!cancelled) window.location.replace("/admin");
      })
      .catch(() => {
        if (!cancelled) setCheckedPlatformAccess(true);
      });
    return () => { cancelled = true; };
  }, [user]);

  if (!user || checkedPlatformAccess) return <CustomerDashboard />;
  return <StateBlock title="Preparing your workspace" message="Taking you to the right Ellenor Events space." />;
}
