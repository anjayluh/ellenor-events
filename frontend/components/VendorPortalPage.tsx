"use client";

import { ProviderQuotes } from "./VendorQuotes";

import { getSessionUser } from "../lib/session";
import { FormEvent, useEffect, useState } from "react";
import { apiDelete, apiDownload, apiGet, apiPost, apiPut } from "../lib/api";
import { StateBlock } from "./StateBlock";
import { PageHeading } from "./PageHeading";
import { ProviderImage } from "./ProviderImage";

type VendorProfile = { user_id: string; business_name: string; category: string; contact_email?: string | null; contact_phone?: string | null; location?: string | null; bio?: string | null; payment_details?: string | null; status: string };
type Portfolio = { id: string; title: string; image_url: string; caption?: string | null };
type Service = { id: string; name: string; category: string; description?: string | null; price_amount: number; currency: string; price_unit: string; inclusions: string[]; exclusions: string[]; optional_extras: string[] };
type ProviderPackage = { id: string; name: string; description?: string | null; price_amount: number; currency: string; price_unit: string; promotional_label?: string | null; service_ids: string[] };
type Booking = { id: string; project_id: string; vendor_user_id: string; status: string; meeting_requested_at?: string | null; meeting_notes?: string | null; project_title?: string | null; event_date?: string | null };
type Payment = { id: string; booking_id: string; amount: number; received_at?: string | null; payment_method?: string | null; payment_reference?: string | null; notes?: string | null };

type ProfileForm = { business_name: string; category: string; contact_email: string; contact_phone: string; location: string; bio: string; payment_details: string };
const emptyProfile: ProfileForm = { business_name: "", category: "", contact_email: "", contact_phone: "", location: "", bio: "", payment_details: "" };
const money = (value: number) => `UGX ${Number(value).toLocaleString()}`;

export function VendorPortalPage() {
  const user = getSessionUser();
  const [profile, setProfile] = useState<VendorProfile | null>(null);
  const [profileForm, setProfileForm] = useState<ProfileForm>(emptyProfile);
  const [portfolio, setPortfolio] = useState<Portfolio[]>([]);
  const [bookings, setBookings] = useState<Booking[]>([]);
  const [services, setServices] = useState<Service[]>([]);
  const [packages, setPackages] = useState<ProviderPackage[]>([]);
  const [payments, setPayments] = useState<Record<string, Payment[]>>({});
  const [portfolioForm, setPortfolioForm] = useState({ title: "", image_url: "", caption: "" });
  const [paymentForm, setPaymentForm] = useState({ booking_id: "", amount: "", received_at: "", payment_method: "mobile_money", payment_reference: "", notes: "" });
  const [serviceForm, setServiceForm] = useState({ name: "", description: "", price_amount: "", price_unit: "PER_EVENT", inclusions: "", exclusions: "", optional_extras: "" });
  const [packageForm, setPackageForm] = useState({ name: "", description: "", price_amount: "", inclusions: "", exclusions: "", optional_extras: "" });
  const [notice, setNotice] = useState("Create your vendor profile, showcase work, and track event bookings.");
  const [processing, setProcessing] = useState<string | null>(null);

  async function loadPortal() {
    try {
      const nextProfile = await apiGet<VendorProfile>("/vendors/portal/profile");
      setProfile(nextProfile);
      setProfileForm({
        business_name: nextProfile.business_name,
        category: nextProfile.category,
        contact_email: nextProfile.contact_email ?? "",
        contact_phone: nextProfile.contact_phone ?? "",
        location: nextProfile.location ?? "",
        bio: nextProfile.bio ?? "",
        payment_details: nextProfile.payment_details ?? ""
      });
      const [nextPortfolio, nextBookings, nextServices, nextPackages] = await Promise.all([apiGet<Portfolio[]>("/vendors/portal/portfolio"), apiGet<Booking[]>("/vendors/portal/bookings"), apiGet<Service[]>("/vendors/portal/services"), apiGet<ProviderPackage[]>("/vendors/portal/packages")]);
      setPortfolio(nextPortfolio);
      setBookings(nextBookings);
      setServices(nextServices);
      setPackages(nextPackages);
    } catch {
      setProfile(null);
    }
  }

  useEffect(() => { void loadPortal(); }, []);

  const nameError = profileForm.business_name && profileForm.business_name.trim().length < 2 ? "Business name must be at least 2 characters." : "";
  const categoryError = profileForm.category && profileForm.category.trim().length < 2 ? "Category must be at least 2 characters." : "";
  const profileValid = Boolean(profileForm.business_name.trim().length >= 2 && profileForm.category.trim().length >= 2 && !nameError && !categoryError && !processing);
  const portfolioValid = Boolean(portfolioForm.title.trim().length >= 2 && /^https?:\/\//.test(portfolioForm.image_url) && !processing);
  const paymentValid = Boolean(paymentForm.booking_id && Number(paymentForm.amount) >= 0 && !processing);

  if (!user) {
    return <StateBlock title="Sign in to manage your provider profile" message="Create or update your service profile, portfolio, bookings, and received payments after signing in." action={{ href: "/login", label: "Go to sign in" }} />;
  }

  if (user.account_type !== "SERVICE_PROVIDER") {
    return <StateBlock title="Provider account required" message="This space is for service providers. Return to your event workspace to continue planning." action={{ href: "/", label: "Back to my workspace" }} />;
  }

  async function saveProfile(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!profileValid) return;
    setProcessing("profile");
    setNotice("Saving vendor profile...");
    try {
      await apiPut<VendorProfile, Record<string, string | null>>("/vendors/portal/profile", {
        business_name: profileForm.business_name.trim(),
        category: profileForm.category.trim(),
        contact_email: profileForm.contact_email.trim() || null,
        contact_phone: profileForm.contact_phone.trim() || null,
        location: profileForm.location.trim() || null,
        bio: profileForm.bio.trim() || null,
        payment_details: profileForm.payment_details.trim() || null
      });
      setNotice("Vendor profile saved.");
      await loadPortal();
    } catch (error) {
      setNotice(error instanceof Error ? error.message : "Could not save profile.");
    } finally {
      setProcessing(null);
    }
  }

  async function addPortfolio(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!portfolioValid) return;
    setProcessing("portfolio");
    try {
      await apiPost<Portfolio, typeof portfolioForm>("/vendors/portal/portfolio", portfolioForm);
      setPortfolioForm({ title: "", image_url: "", caption: "" });
      setNotice("Portfolio item added.");
      await loadPortal();
    } catch (error) {
      setNotice(error instanceof Error ? error.message : "Could not add portfolio item.");
    } finally {
      setProcessing(null);
    }
  }

  const listValue = (value: string) => value.split(",").map((item) => item.trim()).filter(Boolean);

  async function addService(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!serviceForm.name.trim() || Number(serviceForm.price_amount) < 0 || processing) return;
    setProcessing("service");
    try {
      await apiPost<Service, Record<string, unknown>>("/vendors/portal/services", { name: serviceForm.name.trim(), category: profileForm.category.trim() || "OTHER", description: serviceForm.description.trim() || null, price_amount: Number(serviceForm.price_amount), currency: "UGX", price_unit: serviceForm.price_unit, inclusions: listValue(serviceForm.inclusions), exclusions: listValue(serviceForm.exclusions), optional_extras: listValue(serviceForm.optional_extras), is_active: true, sort_order: services.length });
      setServiceForm({ name: "", description: "", price_amount: "", price_unit: "PER_EVENT", inclusions: "", exclusions: "", optional_extras: "" });
      setNotice("Service added to your catalogue.");
      await loadPortal();
    } catch (error) {
      setNotice(error instanceof Error ? error.message : "Could not add service.");
    } finally {
      setProcessing(null);
    }
  }

  async function addPackage(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!packageForm.name.trim() || Number(packageForm.price_amount) < 0 || processing) return;
    setProcessing("package");
    try {
      await apiPost<ProviderPackage, Record<string, unknown>>("/vendors/portal/packages", { name: packageForm.name.trim(), description: packageForm.description.trim() || null, price_amount: Number(packageForm.price_amount), currency: "UGX", price_unit: "PACKAGE", inclusions: listValue(packageForm.inclusions), exclusions: listValue(packageForm.exclusions), optional_extras: listValue(packageForm.optional_extras), service_ids: services.map((service) => service.id), is_active: true, sort_order: packages.length });
      setPackageForm({ name: "", description: "", price_amount: "", inclusions: "", exclusions: "", optional_extras: "" });
      setNotice("Package added to your catalogue.");
      await loadPortal();
    } catch (error) {
      setNotice(error instanceof Error ? error.message : "Could not add package.");
    } finally {
      setProcessing(null);
    }
  }

  async function deletePortfolio(itemId: string) {
    if (processing || !window.confirm("Delete this portfolio photo?")) return;
    setProcessing(`portfolio-delete-${itemId}`);
    try {
      await apiDelete<{ status: string }>(`/vendors/portal/portfolio/${itemId}`);
      await loadPortal();
    } finally {
      setProcessing(null);
    }
  }

  async function downloadCalendar(bookingId: string) {
    setProcessing(`calendar-${bookingId}`);
    try {
      const { blob, filename } = await apiDownload(`/vendors/portal/bookings/${bookingId}/calendar.ics`);
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = filename ?? "ellenor-provider-meeting.ics";
      link.click();
      URL.revokeObjectURL(url);
      setNotice("Calendar file downloaded.");
    } catch (error) {
      setNotice(error instanceof Error ? error.message : "Could not download the calendar file.");
    } finally {
      setProcessing(null);
    }
  }

  async function loadPayments(bookingId: string) {
    const nextPayments = await apiGet<Payment[]>(`/vendors/portal/bookings/${bookingId}/payments`);
    setPayments((current) => ({ ...current, [bookingId]: nextPayments }));
  }

  async function recordPayment(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!paymentValid) return;
    setProcessing("payment");
    try {
      await apiPost<Payment, Record<string, string | number | null>>(`/vendors/portal/bookings/${paymentForm.booking_id}/payments`, {
        amount: Number(paymentForm.amount),
        received_at: paymentForm.received_at || null,
        payment_method: paymentForm.payment_method || null,
        payment_reference: paymentForm.payment_reference.trim() || null,
        notes: paymentForm.notes.trim() || null
      });
      setNotice("Payment recorded.");
      await loadPayments(paymentForm.booking_id);
      setPaymentForm({ booking_id: "", amount: "", received_at: "", payment_method: "mobile_money", payment_reference: "", notes: "" });
    } catch (error) {
      setNotice(error instanceof Error ? error.message : "Could not record payment.");
    } finally {
      setProcessing(null);
    }
  }

  return (
    <section className="stack">
      <PageHeading eyebrow="Vendor workspace" title="Manage your service profile" description="Update your business, showcase your work and manage event bookings." />
      {profile ? <ProviderQuotes /> : null}
      <section className="grid twoColumns">
        <article className="panel actionPanel">
          <p className="eyebrow">Profile</p><h2>{profile ? "Update vendor profile" : "Create vendor profile"}</h2>
          <form className="stack" onSubmit={saveProfile}>
            <label className="formField">Business name<input value={profileForm.business_name} onChange={(event) => setProfileForm((current) => ({ ...current, business_name: event.target.value }))} aria-invalid={Boolean(nameError)} /><span className="helperText">Required. At least 2 characters.</span>{nameError ? <span className="errorText">{nameError}</span> : null}</label>
            <label className="formField">Service category<input value={profileForm.category} onChange={(event) => setProfileForm((current) => ({ ...current, category: event.target.value }))} placeholder="e.g. Decor, catering or photography" aria-invalid={Boolean(categoryError)} />{categoryError ? <span className="errorText">{categoryError}</span> : null}</label>
            <div className="grid twoColumns compactGrid"><label className="formField">Email<input value={profileForm.contact_email} onChange={(event) => setProfileForm((current) => ({ ...current, contact_email: event.target.value }))} /></label><label className="formField">Phone<input value={profileForm.contact_phone} onChange={(event) => setProfileForm((current) => ({ ...current, contact_phone: event.target.value }))} /></label></div>
            <label className="formField">Location<input value={profileForm.location} onChange={(event) => setProfileForm((current) => ({ ...current, location: event.target.value }))} /></label>
            <label className="formField">About your business<textarea rows={3} value={profileForm.bio} onChange={(event) => setProfileForm((current) => ({ ...current, bio: event.target.value }))} /></label>
            <label className="formField">Payment details<input value={profileForm.payment_details} onChange={(event) => setProfileForm((current) => ({ ...current, payment_details: event.target.value }))} placeholder="Mobile money or bank details" /></label>
            <button className="primaryButton" data-icon="✓" disabled={!profileValid} type="submit">{processing === "profile" ? "Saving..." : "Save profile"}</button>
          </form><p role="status">{notice}</p>
        </article>
        <article className="panel actionPanel"><p className="eyebrow">Portfolio</p><h2>Add work photos</h2><form className="stack" onSubmit={addPortfolio}><label className="formField">Title<input value={portfolioForm.title} onChange={(event) => setPortfolioForm((current) => ({ ...current, title: event.target.value }))} /></label><label className="formField">Image URL<input value={portfolioForm.image_url} onChange={(event) => setPortfolioForm((current) => ({ ...current, image_url: event.target.value }))} placeholder="https://..." /><span className="helperText">Use a public image URL from free storage.</span></label><label className="formField">Caption<input value={portfolioForm.caption} onChange={(event) => setPortfolioForm((current) => ({ ...current, caption: event.target.value }))} /></label><button className="primaryButton" data-icon="+" disabled={!portfolioValid} type="submit">{processing === "portfolio" ? "Adding..." : "Add photo"}</button></form></article>
      </section>
      <section className="grid threeColumns">{portfolio.map((item) => <article className="panel resourceCard" key={item.id}><div className="portfolioImage providerImageFrame"><ProviderImage src={item.image_url} alt={item.title} sizes="300px" /></div><h2>{item.title}</h2><p>{item.caption}</p><button className="ghostButton danger" data-icon="−" disabled={Boolean(processing)} type="button" onClick={() => void deletePortfolio(item.id)}>Delete</button></article>)}</section>
      <section className="grid twoColumns">
        <article className="panel actionPanel"><p className="eyebrow">Services</p><h2>Build your service catalogue</h2><form className="stack" onSubmit={(event) => void addService(event)}><label className="formField">Service name<input value={serviceForm.name} onChange={(event) => setServiceForm((current) => ({ ...current, name: event.target.value }))} required /></label><label className="formField">Description<textarea value={serviceForm.description} onChange={(event) => setServiceForm((current) => ({ ...current, description: event.target.value }))} rows={3} /></label><div className="grid twoColumns compactGrid"><label className="formField">Price<input type="number" min="0" disabled={serviceForm.price_unit === "ENQUIRY"} value={serviceForm.price_unit === "ENQUIRY" ? "" : serviceForm.price_amount} onChange={(event) => setServiceForm((current) => ({ ...current, price_amount: event.target.value }))} required /></label><label className="formField">Price unit<select value={serviceForm.price_unit} onChange={(event) => setServiceForm((current) => ({ ...current, price_unit: event.target.value }))}><option value="ENQUIRY">Contact for pricing</option><option value="PER_EVENT">Per event</option><option value="PER_PERSON">Per person</option><option value="PER_ITEM">Per item</option><option value="PER_DAY">Per day</option><option value="PACKAGE">Package</option></select></label></div><label className="formField">Included, separated by commas<input value={serviceForm.inclusions} onChange={(event) => setServiceForm((current) => ({ ...current, inclusions: event.target.value }))} /></label><label className="formField">Optional extras<input value={serviceForm.optional_extras} onChange={(event) => setServiceForm((current) => ({ ...current, optional_extras: event.target.value }))} /></label><label className="formField">Not included<input value={serviceForm.exclusions} onChange={(event) => setServiceForm((current) => ({ ...current, exclusions: event.target.value }))} /></label><button className="primaryButton" type="submit" disabled={processing === "service"}>{processing === "service" ? "Adding..." : "Add service"}</button></form><div className="stack">{services.map((service) => <p key={service.id}><strong>{service.name}</strong> · {service.price_unit === "ENQUIRY" ? "Contact for pricing" : `UGX ${Number(service.price_amount).toLocaleString()} ${service.price_unit}`}</p>)}</div></article>
        <article className="panel actionPanel"><p className="eyebrow">Packages</p><h2>Bundle your services</h2><form className="stack" onSubmit={(event) => void addPackage(event)}><label className="formField">Package name<input value={packageForm.name} onChange={(event) => setPackageForm((current) => ({ ...current, name: event.target.value }))} required /></label><label className="formField">Description<textarea value={packageForm.description} onChange={(event) => setPackageForm((current) => ({ ...current, description: event.target.value }))} rows={3} /></label><label className="formField">Package price<input type="number" min="0" value={packageForm.price_amount} onChange={(event) => setPackageForm((current) => ({ ...current, price_amount: event.target.value }))} required /></label><label className="formField">Included, separated by commas<input value={packageForm.inclusions} onChange={(event) => setPackageForm((current) => ({ ...current, inclusions: event.target.value }))} /></label><label className="formField">Optional extras<input value={packageForm.optional_extras} onChange={(event) => setPackageForm((current) => ({ ...current, optional_extras: event.target.value }))} /></label><label className="formField">Not included<input value={packageForm.exclusions} onChange={(event) => setPackageForm((current) => ({ ...current, exclusions: event.target.value }))} /></label><button className="primaryButton" type="submit" disabled={processing === "package" || !services.length}>{processing === "package" ? "Adding..." : "Add package"}</button>{!services.length ? <span className="helperText">Add at least one service before creating a package.</span> : null}</form><div className="stack">{packages.map((item) => <p key={item.id}><strong>{item.name}</strong> · UGX {Number(item.price_amount).toLocaleString()}</p>)}</div></article>
      </section>
      <section className="grid twoColumns">
        <article className="panel tablePanel"><p className="eyebrow">Bookings</p><h2>Events that booked you</h2><div className="tableScroller"><table className="dataTable"><thead><tr><th>Event</th><th>Status</th><th>Meeting</th><th>Calendar</th><th>Payments</th></tr></thead><tbody>{bookings.map((booking) => <tr key={booking.id}><td>{booking.project_title ?? "Event"}<small>{booking.event_date ?? "Date not set"}</small></td><td>{booking.status.replaceAll("_", " ")}</td><td>{booking.meeting_requested_at ? new Date(booking.meeting_requested_at).toLocaleString() : "Not scheduled"}<small>{booking.meeting_notes}</small></td><td><button className="ghostButton" disabled={!booking.meeting_requested_at || Boolean(processing)} type="button" onClick={() => void downloadCalendar(booking.id)}>{processing === `calendar-${booking.id}` ? "Preparing..." : "Add to calendar"}</button></td><td><button className="ghostButton" data-icon="▦" type="button" onClick={() => { setPaymentForm((current) => ({ ...current, booking_id: booking.id })); void loadPayments(booking.id); }}>Payments</button></td></tr>)}</tbody></table></div></article>
        <article className="panel actionPanel"><p className="eyebrow">Payments</p><h2>Record received payment</h2><form className="stack" onSubmit={recordPayment}><label className="formField">Booking<select value={paymentForm.booking_id} onChange={(event) => setPaymentForm((current) => ({ ...current, booking_id: event.target.value }))}><option value="">Choose booking</option>{bookings.map((booking) => <option key={booking.id} value={booking.id}>{booking.project_id} · {booking.status}</option>)}</select></label><label className="formField">Amount<input inputMode="numeric" value={paymentForm.amount} onChange={(event) => setPaymentForm((current) => ({ ...current, amount: event.target.value }))} /></label><label className="formField">Received date<input type="date" value={paymentForm.received_at} onChange={(event) => setPaymentForm((current) => ({ ...current, received_at: event.target.value }))} /></label><label className="formField">Method<input value={paymentForm.payment_method} onChange={(event) => setPaymentForm((current) => ({ ...current, payment_method: event.target.value }))} /></label><label className="formField">Reference<input value={paymentForm.payment_reference} onChange={(event) => setPaymentForm((current) => ({ ...current, payment_reference: event.target.value }))} /></label><button className="primaryButton" data-icon="+" disabled={!paymentValid} type="submit">{processing === "payment" ? "Recording..." : "Record payment"}</button></form>{paymentForm.booking_id && payments[paymentForm.booking_id]?.map((payment) => <p key={payment.id}>{money(payment.amount)} · {payment.payment_method ?? "method not set"}</p>)}</article>
      </section>
    </section>
  );
}
