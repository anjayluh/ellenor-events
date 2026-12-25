"use client";

import Link from "next/link";
import { FormEvent, useCallback, useEffect, useState } from "react";
import { apiGet, apiPatch, apiPost } from "../lib/api";
import type { Project } from "../lib/types";

type Quote = {
  id: string;
  vendor_user_id: string | null;
  project_vendor_id?: string | null;
  subject: string;
  message: string;
  status: string;
  quote_amount: string | null;
  quote_currency: string;
  quote_notes: string | null;
  approved_at: string | null;
  booking_id: string | null;
};

function useQuotes(path: string) {
  const [quotes, setQuotes] = useState<Quote[] | null>(null);
  const [loadError, setLoadError] = useState(false);
  const load = useCallback(async () => {
    setLoadError(false);
    try {
      setQuotes(await apiGet<Quote[]>(path));
    } catch {
      setLoadError(true);
    }
  }, [path]);
  useEffect(() => { void load(); }, [load]);
  return { quotes, loadError, load };
}

function quoteAmount(quote: Quote) {
  return quote.quote_amount === null ? "No quote submitted" : `${quote.quote_currency} ${Number(quote.quote_amount).toLocaleString("en-UG")}`;
}

function QuoteLoadState({ error, empty, retry }: { error: boolean; empty: string; retry: () => void }) {
  if (error) return <div role="alert"><p>Could not load quotations.</p><button type="button" className="secondaryButton" onClick={retry}>Try again</button></div>;
  return <p role="status">{empty}</p>;
}

export function EventVendorQuotes({ project, vendors }: { project: Project; vendors: { id: string; name: string }[] }) {
  const path = `/vendors/projects/${project.id}/enquiries`;
  const { quotes, loadError, load } = useQuotes(path);
  const [pending, setPending] = useState<{ id: string; action: "approve" | "confirm" } | null>(null);
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");
  const canApprove = ["OWNER", "PARTNER", "COMMITTEE_CHAIR"].includes(project.role ?? "");
  const canConfirm = canApprove && (["OWNER", "PARTNER"].includes(project.role ?? "") || project.permissions?.includes("budget.edit"));

  async function recordQuote(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const element = event.currentTarget;
    setBusy(true);
    setError("");
    setNotice("");
    try {
      await apiPost(`/vendors/projects/${project.id}/manual-quotes`, {
        project_vendor_id: form.get("vendor"), subject: form.get("subject"),
        quote_amount: form.get("amount"), quote_currency: "UGX", quote_notes: form.get("notes") || null,
      });
      element.reset();
      setNotice("Quotation recorded. Review and approve it before confirming a booking.");
      await load();
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : "Could not record the quotation.");
    } finally { setBusy(false); }
  }

  async function proceed(quote: Quote, action: "approve" | "confirm") {
    setBusy(true);
    setNotice("");
    setError("");
    try {
      await apiPost(`${path}/${quote.id}/${action}`, action === "approve" ? {
        quote_amount: quote.quote_amount, quote_currency: quote.quote_currency, quote_notes: quote.quote_notes,
      } : {});
      setNotice(action === "approve" ? "Quotation approved. No booking or payment was made." : "Booking confirmed and budget commitment added. No payment was made.");
      setPending(null);
      await load();
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : "Could not save this change. Try again.");
    } finally {
      setBusy(false);
    }
  }

  return <section className="panel stack">
    <h2>Quotations and bookings</h2>
    <p>Compare provider quotes, approve the terms, then confirm the booking to add the quoted amount to your event budget.</p>
    {notice ? <p role="status">{notice}</p> : null}
    {error ? <p role="alert">{error}</p> : null}
    {vendors.length ? <details><summary>Record a supplier quotation</summary>
      <form className="stack" onSubmit={(event) => void recordQuote(event)}>
        <label className="formField">Supplier<select name="vendor" required defaultValue=""><option value="" disabled>Select supplier</option>{vendors.map((vendor) => <option key={vendor.id} value={vendor.id}>{vendor.name}</option>)}</select></label>
        <label className="formField">Quotation title<input name="subject" minLength={2} maxLength={180} required /></label>
        <label className="formField">Quoted amount (UGX)<input name="amount" type="number" min="0" max="9999999999.99" step="0.01" required /></label>
        <label className="formField">Terms and notes<textarea name="notes" maxLength={4000} /></label>
        <button className="primaryButton" disabled={busy} type="submit">Record quotation</button>
      </form>
    </details> : null}
    {!quotes?.length || loadError ? <QuoteLoadState error={loadError} empty={quotes ? "No enquiries yet. Open a provider profile to request a quotation." : "Loading quotations…"} retry={() => void load()} /> : <ul className="stack">
      {quotes.map((quote) => <li className="stack" key={quote.id}>
        <div><h3>{quote.subject}</h3>{quote.vendor_user_id ? <Link href={`/vendor-marketplace/${quote.vendor_user_id}`}>View provider</Link> : <span>Recorded by event team</span>}</div>
        <p><strong>{quoteAmount(quote)}</strong> · {quote.booking_id ? "Booked" : quote.approved_at ? "Approved" : quote.status.toLowerCase()}</p>
        {quote.quote_notes ? <p>{quote.quote_notes}</p> : null}
        {pending?.id === quote.id ? <div className="buttonRow compactButtons">
          <p>{pending.action === "approve" ? "Approve these exact terms? This does not book the supplier." : "Confirm this booking and add the full quoted amount to your budget? No money will move."}</p>
          <button type="button" className="primaryButton" disabled={busy} onClick={() => void proceed(quote, pending.action)}>{pending.action === "approve" ? "Confirm approval" : "Confirm booking and add commitment"}</button>
          <button type="button" className="secondaryButton" disabled={busy} onClick={() => setPending(null)}>Cancel</button>
        </div> : quote.booking_id ? <Link href={`/budget?project=${project.id}`}>View event budget</Link>
          : quote.approved_at && canConfirm ? <button type="button" className="secondaryButton" disabled={busy} onClick={() => setPending({ id: quote.id, action: "confirm" })}>Confirm booking</button>
          : quote.status === "QUOTED" && canApprove ? <button type="button" className="secondaryButton" disabled={busy} onClick={() => setPending({ id: quote.id, action: "approve" })}>Approve quotation</button> : null}
      </li>)}
    </ul>}
  </section>;
}

export function ProviderQuotes() {
  const path = "/vendors/portal/enquiries";
  const { quotes, loadError, load } = useQuotes(path);
  const [busy, setBusy] = useState<string | null>(null);
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");

  return <section className="panel stack">
    <h2>Customer enquiries</h2>
    {notice ? <p role="status">{notice}</p> : null}
    {error ? <p role="alert">{error}</p> : null}
    {!quotes?.length || loadError ? <QuoteLoadState error={loadError} empty={quotes ? "No customer enquiries yet." : "Loading enquiries…"} retry={() => void load()} /> : <ul className="stack">
      {quotes.map((quote) => <li key={quote.id}>
        <h3>{quote.subject}</h3><p>{quote.message}</p>
        <p>{quoteAmount(quote)} · {quote.approved_at ? "Approved" : quote.status.toLowerCase()}</p>
        {["PENDING", "QUOTED"].includes(quote.status) ? <form className="stack" onSubmit={async (event) => {
          event.preventDefault();
          const form = new FormData(event.currentTarget);
          setBusy(quote.id);
          setNotice("");
          setError("");
          try {
            await apiPatch(`${path}/${quote.id}`, { status: "QUOTED", quote_amount: form.get("amount"), quote_notes: form.get("terms") });
            setNotice("Quotation saved. The event planner can review it.");
            await load();
          } catch (failure) {
            setError(failure instanceof Error ? failure.message : "Could not save the quotation.");
          } finally {
            setBusy(null);
          }
        }}>
          <label className="formField">Quote amount ({quote.quote_currency})<input name="amount" type="number" min="0" max="9999999999.99" step="0.01" defaultValue={quote.quote_amount ?? ""} required /></label>
          <label className="formField">Quote terms<textarea name="terms" maxLength={4000} defaultValue={quote.quote_notes ?? ""} /></label>
          <button type="submit" className="secondaryButton" disabled={busy !== null}>{quote.status === "QUOTED" ? "Update quotation" : "Submit quotation"}</button>
        </form> : quote.quote_notes ? <p>{quote.quote_notes}</p> : null}
      </li>)}
    </ul>}
  </section>;
}
