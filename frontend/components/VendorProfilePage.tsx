"use client";

import { useParams } from "next/navigation";
import Link from "next/link";
import { FormEvent, useEffect, useState } from "react";
import { apiGet, apiPost, apiPut } from "../lib/api";
import { useActiveProject } from "../lib/useActiveProject";
import { EventScopedHeader } from "./EventWorkspaceGuard";
import { StateBlock } from "./StateBlock";

type Media = { id: string; media_kind: string; media_url: string; alt_text: string; caption?: string | null; sort_order: number };
type Service = { id: string; name: string; category: string; description?: string | null; price_amount: number; currency: string; price_unit: string; duration_minutes?: number | null; inclusions: string[]; exclusions: string[]; optional_extras: string[]; image_url?: string | null };
type Package = { id: string; name: string; description?: string | null; price_amount: number; currency: string; price_unit: string; inclusions: string[]; exclusions: string[]; optional_extras: string[]; promotional_label?: string | null; image_url?: string | null; service_ids: string[] };
type Portfolio = { id: string; title: string; image_url: string; caption?: string | null };
type Provider = { user_id: string; business_name: string; category: string; contact_email?: string | null; contact_phone?: string | null; location?: string | null; bio?: string | null; status: string; media: Media[]; portfolio: Portfolio[]; services: Service[]; packages: Package[] };

const money = (amount: number, currency: string) => `${currency} ${Number(amount).toLocaleString()}`;

export function VendorProfilePage() {
  const params = useParams<{ vendorUserId: string }>();
  const { projects, project, selectProject } = useActiveProject();
  const [provider, setProvider] = useState<Provider | null>(null);
  const [notice, setNotice] = useState("");
  const [subject, setSubject] = useState("Enquiry about your services");
  const [message, setMessage] = useState("Please share availability and a quotation for our event.");
  const [serviceId, setServiceId] = useState("");
  const [packageId, setPackageId] = useState("");
  const [processing, setProcessing] = useState(false);
  const [shortlistedProject, setShortlistedProject] = useState<string | null>(null);
  const canShortlist = Boolean(project && (["OWNER", "PARTNER", "COMMITTEE_CHAIR"].includes(project.role ?? "") || project.permissions?.includes("vendors.manage")));

  useEffect(() => {
    if (!params.vendorUserId) return;
    void apiGet<Provider>(`/vendors/marketplace/${params.vendorUserId}`).then(setProvider).catch((error) => setNotice(error instanceof Error ? error.message : "We could not open this provider profile."));
  }, [params.vendorUserId]);

  async function sendEnquiry(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!provider || !project || processing) return;
    setProcessing(true);
    setNotice("Sending your enquiry...");
    try {
      await apiPost(`/vendors/projects/${project.id}/enquiries`, {
        vendor_user_id: provider.user_id,
        subject: subject.trim(),
        message: message.trim(),
        service_id: serviceId || null,
        package_id: packageId || null
      });
      setNotice("Your enquiry has been sent to the provider.");
    } catch (error) {
      setNotice(error instanceof Error ? error.message : "We could not send your enquiry.");
    } finally {
      setProcessing(false);
    }
  }

  async function requestMeeting() {
    if (!provider || !project || processing) return;
    setProcessing(true);
    setNotice("Requesting a provider meeting...");
    try {
      await apiPost(`/vendors/projects/${project.id}/bookings`, { vendor_user_id: provider.user_id, meeting_notes: `Meeting requested for ${project.title}` });
      setNotice("Meeting request recorded. The provider can now respond in their portal.");
    } catch (error) {
      setNotice(error instanceof Error ? error.message : "We could not request a meeting.");
    } finally {
      setProcessing(false);
    }
  }

  async function shortlist() {
    if (!provider || !project || !canShortlist || processing) return;
    setProcessing(true);
    setNotice("");
    try {
      await apiPut(`/projects/${project.id}/vendors/marketplace/${provider.user_id}`, {});
      setShortlistedProject(project.id);
      setNotice(`Provider saved to ${project.title}. No invitation or booking was sent.`);
    } catch (error) {
      setNotice(error instanceof Error ? error.message : "We could not save this provider. Please try again.");
    } finally {
      setProcessing(false);
    }
  }

  if (!provider) {
    return <StateBlock title="Provider profile unavailable" message={notice || "We could not find this provider."} action={{ href: "/vendor-marketplace", label: "Back to marketplace" }} />;
  }

  const cover = provider.media.find((item) => item.media_kind === "COVER") ?? provider.media[0];

  return (
    <section className="stack">
      <div className="pageBackLink"><Link href="/vendor-marketplace">← Back to marketplace</Link></div>
      {projects.length ? <EventScopedHeader projects={projects} project={project} onSelect={selectProject} /> : null}
      <article className="hero providerProfileHero" style={cover ? { backgroundImage: `linear-gradient(90deg, rgba(31, 28, 40, .88), rgba(31, 28, 40, .45)), url(${cover.media_url})` } : undefined}>
        <p className="eyebrow">{provider.category}</p>
        <h1>{provider.business_name}</h1>
        <p>{provider.bio || "A service provider ready to help shape your event."}</p>
        <p className="helperText">{provider.location || "Uganda"}{provider.contact_email ? ` · ${provider.contact_email}` : ""}</p>
        <div className="profileStats"><span><strong>{provider.services.length}</strong> services</span><span><strong>{provider.packages.length}</strong> packages</span><span><strong>{provider.media.length + provider.portfolio.length}</strong> sample images</span></div>
      </article>

      <section className="grid twoColumns">
        <article className="panel actionPanel">
          <p className="eyebrow">Explore</p>
          <h2>Services and packages</h2>
          <p>Review what this provider offers before starting a conversation.</p>
          <div className="buttonRow">
            {canShortlist && project ? shortlistedProject === project.id ? <Link className="secondaryButton" href={`/vendors?project=${project.id}`}>Open event suppliers</Link> : <button type="button" className="secondaryButton" disabled={processing} onClick={() => void shortlist()}>Save to event shortlist</button> : null}
            <button className="primaryButton" type="button" disabled={!project || processing} onClick={() => void requestMeeting()}>Request a meeting</button>
          </div>
          {!project ? <p className="helperText">Select an event from the marketplace to contact this provider.</p> : null}
        </article>
        <article className="panel actionPanel">
          <p className="eyebrow">Contact provider</p>
          <h2>Ask for a quotation</h2>
          <form className="stack" onSubmit={(event) => void sendEnquiry(event)}>
            <label className="formField">Subject<input value={subject} onChange={(event) => setSubject(event.target.value)} required /></label>
            <label className="formField">Service<select value={serviceId} onChange={(event) => setServiceId(event.target.value)}><option value="">General enquiry</option>{provider.services.map((service) => <option key={service.id} value={service.id}>{service.name}</option>)}</select></label>
            <label className="formField">Package<select value={packageId} onChange={(event) => setPackageId(event.target.value)}><option value="">No package selected</option>{provider.packages.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}</select></label>
            <label className="formField">Message<textarea value={message} onChange={(event) => setMessage(event.target.value)} rows={4} required /></label>
            <button className="primaryButton" type="submit" disabled={!project || processing}>{processing ? "Sending..." : "Send enquiry"}</button>
          </form>
          {notice ? <p role="status">{notice}</p> : null}
        </article>
      </section>

      {provider.services.length ? <section className="stack"><div><p className="eyebrow">Services</p><h2>What they offer</h2></div><div className="grid twoColumns">{provider.services.map((service) => <article className="panel resourceCard" key={service.id}>{service.image_url ? <div className="portfolioImage imagePreview" role="img" aria-label={service.name} style={{ backgroundImage: `url(${service.image_url})` }} /> : null}<p className="eyebrow">{service.category} · {service.price_unit}</p><h3>{service.name}</h3><p>{service.description}</p><strong>{money(service.price_amount, service.currency)}</strong>{service.duration_minutes ? <p className="helperText">{service.duration_minutes} minutes</p> : null}<DetailList label="Included" items={service.inclusions} /><DetailList label="Optional extras" items={service.optional_extras} /><DetailList label="Not included" items={service.exclusions} /></article>)}</div></section> : <article className="panel"><h2>Services coming soon</h2><p>This provider is preparing a detailed service catalogue.</p></article>}

      {provider.packages.length ? <section className="stack"><div><p className="eyebrow">Packages</p><h2>Ways to work together</h2></div><div className="grid threeColumns">{provider.packages.map((item) => <article className="panel resourceCard" key={item.id}>{item.image_url ? <div className="portfolioImage imagePreview" role="img" aria-label={item.name} style={{ backgroundImage: `url(${item.image_url})` }} /> : null}{item.promotional_label ? <p className="eyebrow">{item.promotional_label}</p> : null}<h3>{item.name}</h3><p>{item.description}</p><strong>{money(item.price_amount, item.currency)} · {item.price_unit}</strong><DetailList label="Included" items={item.inclusions} /><DetailList label="Optional extras" items={item.optional_extras} /><DetailList label="Not included" items={item.exclusions} /></article>)}</div></section> : null}

      {provider.media.length || provider.portfolio.length ? <section className="stack"><div><p className="eyebrow">Gallery</p><h2>Sample work</h2><p className="helperText">Demo portfolio imagery is labelled as sample work and is not a claim of verified customer work.</p></div><div className="portfolioGrid">{[...provider.media, ...provider.portfolio.map((item) => ({ id: item.id, media_kind: "PORTFOLIO", media_url: item.image_url, alt_text: item.title, caption: item.caption, sort_order: 0 }))].map((item) => <figure key={item.id}><div className="portfolioThumb imagePreview" role="img" aria-label={item.alt_text} style={{ backgroundImage: `url(${item.media_url})` }} /><figcaption>{item.caption || item.alt_text}</figcaption></figure>)}</div></section> : null}
    </section>
  );
}

function DetailList({ label, items }: { label: string; items: string[] }) {
  if (!items.length) return null;
  return <div className="detailList"><strong>{label}</strong><ul>{items.map((item) => <li key={item}>{item}</li>)}</ul></div>;
}
