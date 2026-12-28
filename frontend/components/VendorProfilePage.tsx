"use client";

import { useParams } from "next/navigation";
import Link from "next/link";
import { FormEvent, useEffect, useState } from "react";
import { apiGet, apiPost, apiPut } from "../lib/api";
import { useActiveProject } from "../lib/useActiveProject";
import { EventScopedHeader } from "./EventWorkspaceGuard";
import { StateBlock } from "./StateBlock";
import { ProviderGallery } from "./ProviderGallery";
import { ProviderImage } from "./ProviderImage";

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
  const [loading, setLoading] = useState(true);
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
    let active = true;
    setLoading(true);
    setProvider(null);
    void apiGet<Provider>(`/vendors/marketplace/${params.vendorUserId}`).then((result) => {
      if (active) setProvider(result);
    }).catch((error: unknown) => {
      if (active) setNotice(error instanceof Error ? error.message : "We could not open this provider profile.");
    }).finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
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

  if (loading) return <StateBlock title="Loading vendor profile" message="Preparing the provider’s details." />;
  if (!provider) {
    return <StateBlock title="Vendor profile unavailable" message={notice || "We could not find this provider."} action={{ href: "/vendor-marketplace", label: "Back to vendors" }} />;
  }

  const cover = provider.media.find((item) => item.media_kind === "COVER") ?? provider.media[0];

  return (
    <section className="stack">
      <div className="pageBackLink"><Link href="/vendor-marketplace">← Back to vendors</Link></div>
      {projects.length ? <EventScopedHeader projects={projects} project={project} onSelect={selectProject} /> : null}
      <article className="vendorProfileIntro">
        <div className="vendorProfileCopy">
          <p className="eyebrow">{provider.category}</p>
          <h1>{provider.business_name}</h1>
          {provider.bio ? <p>{provider.bio}</p> : null}
          {provider.location ? <p className="vendorLocation">{provider.location}</p> : null}
          <div className="profileStats"><span><strong>{provider.services.length}</strong> services</span><span><strong>{provider.packages.length}</strong> packages</span></div>
        </div>
        {cover ? <div className="vendorProfileCover"><ProviderImage key={cover.media_url} src={cover.media_url} alt={cover.alt_text || provider.business_name} sizes="(max-width: 760px) 100vw, 40vw" />{cover.caption?.startsWith("AI-generated") ? <span className="providerImageDisclosure">AI-generated editorial illustration</span> : null}</div> : null}
      </article>

      <section className="vendorContactSection">
        <article className="vendorContactIntro">
          <p className="eyebrow">Planning with this vendor</p>
          <h2>Start a conversation</h2>
          <p>Save this provider to your event or ask about availability and pricing.</p>
          <div className="buttonRow">
            {provider.contact_email ? <a className="secondaryButton" href={`mailto:${provider.contact_email}`}>Email</a> : null}
            {provider.contact_phone ? <a className="secondaryButton" href={`tel:${provider.contact_phone.replace(/[^+0-9]/g, "")}`}>Call</a> : null}
            {provider.contact_phone && provider.contact_phone.replace(/[^0-9]/g, "").length >= 10 ? <a className="secondaryButton" href={`https://wa.me/${provider.contact_phone.replace(/[^0-9]/g, "")}`} target="_blank" rel="noreferrer">WhatsApp</a> : null}
          </div>
          <div className="buttonRow">
            {!project ? <Link className="primaryButton" href="/login">Sign in to contact</Link> : null}
            {canShortlist && project ? shortlistedProject === project.id ? <Link className="secondaryButton" href={`/vendors?project=${project.id}`}>Open event suppliers</Link> : <button type="button" className="secondaryButton" disabled={processing} onClick={() => void shortlist()}>Save to event shortlist</button> : null}
            {project ? <button className="secondaryButton" type="button" disabled={processing} onClick={() => void requestMeeting()}>Request a meeting</button> : null}
          </div>
          {!project ? <p className="helperText">Choose an event after signing in to send an enquiry.</p> : null}
        </article>
        {project ? <article className="panel actionPanel">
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
        </article> : null}
      </section>

      {provider.services.length ? <section className="stack"><div><p className="eyebrow">Services</p><h2>What they offer</h2></div><div className="grid twoColumns">{provider.services.map((service) => <article className="panel resourceCard" key={service.id}>{service.image_url ? <div className="portfolioImage providerImageFrame"><ProviderImage src={service.image_url} alt={service.name} sizes="300px" /></div> : null}<p className="eyebrow">{service.category} · {service.price_unit}</p><h3>{service.name}</h3><p>{service.description}</p>{service.price_unit === "ENQUIRY" ? <strong>Contact for pricing</strong> : <strong>{money(service.price_amount, service.currency)}</strong>}{service.duration_minutes ? <p className="helperText">{service.duration_minutes} minutes</p> : null}<DetailList label="Included" items={service.inclusions} /><DetailList label="Optional extras" items={service.optional_extras} /><DetailList label="Not included" items={service.exclusions} /></article>)}</div></section> : <article className="panel"><h2>Services coming soon</h2><p>This provider is preparing a detailed service catalogue.</p></article>}

      {provider.packages.length ? <section className="stack"><div><p className="eyebrow">Packages</p><h2>Ways to work together</h2></div><div className="grid threeColumns">{provider.packages.map((item) => <article className="panel resourceCard" key={item.id}>{item.image_url ? <div className="portfolioImage providerImageFrame"><ProviderImage src={item.image_url} alt={item.name} sizes="300px" /></div> : null}{item.promotional_label ? <p className="eyebrow">{item.promotional_label}</p> : null}<h3>{item.name}</h3><p>{item.description}</p><strong>{money(item.price_amount, item.currency)} · {item.price_unit}</strong><DetailList label="Included" items={item.inclusions} /><DetailList label="Optional extras" items={item.optional_extras} /><DetailList label="Not included" items={item.exclusions} /></article>)}</div></section> : null}

      <ProviderGallery images={[
        ...provider.media.map((item) => ({ id: item.id, url: item.media_url, description: item.alt_text || provider.business_name, caption: item.caption })),
        ...provider.portfolio.map((item) => ({ id: item.id, url: item.image_url, description: item.title, caption: item.caption }))
      ].filter((item, index, items) => items.findIndex((candidate) => candidate.url === item.url) === index)} />
    </section>
  );
}

function DetailList({ label, items }: { label: string; items: string[] }) {
  if (!items.length) return null;
  return <div className="detailList"><strong>{label}</strong><ul>{items.map((item) => <li key={item}>{item}</li>)}</ul></div>;
}
