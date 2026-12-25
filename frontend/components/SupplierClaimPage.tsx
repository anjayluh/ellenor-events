"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { apiPost } from "../lib/api";
import { getSessionUser } from "../lib/session";

export function SupplierClaimPage() {
  const [token, setToken] = useState<string | null>(null);
  const [signedIn, setSignedIn] = useState(false);
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);
  const [accepted, setAccepted] = useState(false);

  useEffect(() => {
    const incoming = new URLSearchParams(window.location.hash.slice(1)).get("token");
    if (incoming) {
      sessionStorage.setItem("supplier-claim-token", incoming);
      window.history.replaceState(null, "", window.location.pathname);
    }
    setToken(incoming || sessionStorage.getItem("supplier-claim-token"));
    setSignedIn(Boolean(getSessionUser()));
  }, []);

  async function accept() {
    if (!token) return;
    setBusy(true);
    try {
      await apiPost("/vendors/supplier-claims/accept", { token });
      sessionStorage.removeItem("supplier-claim-token");
      setToken(null);
      setAccepted(true);
    } catch (error) { setNotice(error instanceof Error ? error.message : "The invitation could not be accepted."); }
    finally { setBusy(false); }
  }

  return <main className="panel authPanel stack supplierClaim">
    <p className="eyebrow">Ellenor Events</p><h1>Connect your business</h1>
    {accepted ? <p role="status">Your provider profile is connected.</p> : token ? <>
      <p>Accept this invitation to connect your verified provider profile. This does not give you access to the customer’s event workspace.</p>
      {signedIn ? <><button className="primaryButton" disabled={busy} onClick={() => void accept()}>{busy ? "Connecting…" : "Accept invitation"}</button>
        <Link href="/vendor-portal">Complete your provider profile</Link></> : <><p>Sign in with the email that received this invitation. If you are new, create a service-provider account and confirm your email first.</p>
        <Link className="primaryButton" href="/login">Sign in</Link><Link href="/register">Create an account</Link></>}
    </> : <p>Invitation not found or no longer available. Open the link in your invitation email again.</p>}
    {notice ? <p role="alert">{notice}</p> : null}
  </main>;
}
