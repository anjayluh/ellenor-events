"use client";

import { FormEvent, useState } from "react";
import { apiPost } from "../lib/api";

export function SupplierClaimInvite({ projectId, vendorId, defaultEmail }: { projectId: string; vendorId: string; defaultEmail?: string | null }) {
  const [email, setEmail] = useState(defaultEmail ?? "");
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState("");

  async function send(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    try {
      await apiPost(`/projects/${projectId}/vendors/${vendorId}/claim-invite`, { email });
      setNotice("Invitation sent to the supplier.");
    } catch (error) { setNotice(error instanceof Error ? error.message : "The invitation could not be sent."); }
    finally { setBusy(false); }
  }

  return <form className="stack" onSubmit={(event) => void send(event)}>
    <label className="formField">Supplier invitation email
      <input type="email" required value={email} onChange={(event) => setEmail(event.target.value)} />
      <span className="helperText">Invite the supplier to connect a verified provider profile. No event access is shared.</span>
    </label>
    <button className="secondaryButton" disabled={busy} type="submit">{busy ? "Sending…" : "Send supplier invitation"}</button>
    {notice ? <p role="status">{notice}</p> : null}
  </form>;
}
