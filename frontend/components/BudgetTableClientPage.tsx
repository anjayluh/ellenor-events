"use client";

import Link from "next/link";
import { FormEvent, useCallback, useEffect, useMemo, useState } from "react";
import { apiDelete, apiGet, apiPatch, apiPost } from "../lib/api";
import type { BudgetItemSummary, Project, ProjectBudgetCategory, ProjectBudgetItem, ProjectVendorOption } from "../lib/types";
import { useActiveProject } from "../lib/useActiveProject";
import { EventScopedHeader, EventWorkspaceGuard } from "./EventWorkspaceGuard";
import { FunctionScopeSelect, initialFunctionScope, scopeQuery, useFunctionOptions } from "./FunctionScopeSelect";
import { StateBlock } from "./StateBlock";
import { WorkspaceDataState } from "./WorkspaceDataState";

type BudgetStatus = "PLANNED" | "QUOTED" | "COMMITTED" | "PARTIALLY_PAID" | "PAID" | "CANCELLED";
type BudgetForm = {
  function_id: string;
  name: string;
  category_id: string;
  category: string;
  description: string;
  vendor_id: string;
  planned_amount: string;
  committed_amount: string;
  actual_amount: string;
  paid_amount: string;
  currency: string;
  due_date: string;
  status: BudgetStatus;
  notes: string;
};
type BudgetFilters = { function_id: string; search: string; category: string; status: string; vendor_id: string; payment_filter: string; overdue: boolean };
type BudgetPayload = {
  function_id: string | null;
  name: string;
  category_id: string | null;
  category: string;
  description: string | null;
  vendor_id: string | null;
  planned_amount: string;
  committed_amount: string;
  actual_amount: string;
  paid_amount: string;
  currency: string;
  due_date: string | null;
  status: BudgetStatus;
  notes: string | null;
};
type CategoryForm = { name: string; description: string; sort_order: string };
type CategoryPayload = { name: string; description: string | null; sort_order: number };

const emptyForm: BudgetForm = { function_id: "", name: "", category_id: "", category: "", description: "", vendor_id: "", planned_amount: "0", committed_amount: "0", actual_amount: "0", paid_amount: "0", currency: "UGX", due_date: "", status: "PLANNED", notes: "" };
const emptyFilters: BudgetFilters = { function_id: "", search: "", category: "", status: "", vendor_id: "", payment_filter: "", overdue: false };
const emptyCategoryForm: CategoryForm = { name: "", description: "", sort_order: "0" };
const budgetCategories = ["Venue", "Catering", "Decor", "Photography", "Videography", "Attire", "Makeup", "Hair", "Transport", "Cake", "Entertainment", "Invitations", "Gifts", "Ceremony", "Reception", "Planner / Coordinator", "Other"];
const budgetStatuses: Array<{ value: BudgetStatus; label: string; hint: string }> = [
  { value: "PLANNED", label: "Planned", hint: "A cost you are estimating before quotes or commitments." },
  { value: "QUOTED", label: "Quoted", hint: "A provider or supplier has given you a quoted amount." },
  { value: "COMMITTED", label: "Committed", hint: "You have agreed this amount but not paid yet." },
  { value: "PARTIALLY_PAID", label: "Partially paid", hint: "Some payment has been made and a balance remains." },
  { value: "PAID", label: "Paid", hint: "The committed amount has been fully cleared." },
  { value: "CANCELLED", label: "Cancelled", hint: "This cost is no longer active." }
];

function canEditBudget(project?: Project | null) {
  return Boolean(project?.role === "OWNER" || project?.role === "PARTNER" || project?.permissions?.includes("budget.edit"));
}

function numericValue(value: string | number | null | undefined) {
  const parsed = Number(value ?? 0);
  return Number.isFinite(parsed) ? parsed : 0;
}

function formatMoney(value: string | number | null | undefined, currency = "UGX") {
  return new Intl.NumberFormat("en-UG", { style: "currency", currency, maximumFractionDigits: 0 }).format(numericValue(value));
}

function titleCase(value: string) {
  return value.replaceAll("_", " ").toLowerCase().replace(/\b\w/g, (letter) => letter.toUpperCase());
}

function statusLabel(value: string) {
  return budgetStatuses.find((status) => status.value === value)?.label ?? titleCase(value);
}

function vendorCategoryLabel(value: string) {
  return titleCase(value);
}

function statusHint(value: string) {
  return budgetStatuses.find((status) => status.value === value)?.hint ?? "Budget stage imported for continuity.";
}

function buildQuery(filters: BudgetFilters) {
  const params = new URLSearchParams();
  if (filters.function_id) params.set("function_id", filters.function_id);
  if (filters.search.trim()) params.set("search", filters.search.trim());
  if (filters.category.trim()) params.set("category", filters.category.trim());
  if (filters.status.trim()) params.set("status", filters.status.trim());
  if (filters.vendor_id.trim()) params.set("vendor_id", filters.vendor_id.trim());
  if (filters.payment_filter.trim()) params.set("payment_filter", filters.payment_filter.trim());
  if (filters.overdue) params.set("overdue", "true");
  const query = params.toString();
  return query ? `?${query}` : "";
}

function normalizeApiMessage(error: unknown) {
  return error instanceof Error ? error.message : "We could not complete that request.";
}

function toPayload(form: BudgetForm, categoryId: string | null): BudgetPayload {
  return {
    name: form.name.trim(),
    function_id: form.function_id || null,
    category_id: categoryId,
    category: form.category.trim(),
    description: form.description.trim() || null,
    vendor_id: form.vendor_id || null,
    planned_amount: form.planned_amount.trim() || "0",
    committed_amount: form.committed_amount.trim() || "0",
    actual_amount: form.actual_amount.trim() || "0",
    paid_amount: form.paid_amount.trim() || "0",
    currency: form.currency.trim().toUpperCase() || "UGX",
    due_date: form.due_date || null,
    status: form.status,
    notes: form.notes.trim() || null
  };
}

function formFromItem(item: ProjectBudgetItem): BudgetForm {
  return {
    name: item.name,
    function_id: item.function_id ?? "",
    category_id: item.category_id ?? "",
    category: item.category,
    description: item.description ?? "",
    vendor_id: item.vendor_id ?? "",
    planned_amount: String(item.planned_amount ?? "0"),
    committed_amount: String(item.committed_amount ?? "0"),
    actual_amount: String(item.actual_amount ?? "0"),
    paid_amount: String(item.paid_amount ?? "0"),
    currency: item.currency ?? "UGX",
    due_date: item.due_date ?? "",
    status: item.status as BudgetStatus,
    notes: item.notes ?? ""
  };
}

function validateForm(form: BudgetForm) {
  const planned = numericValue(form.planned_amount);
  const committed = numericValue(form.committed_amount);
  const actual = numericValue(form.actual_amount);
  const paid = numericValue(form.paid_amount);
  const payable = actual > 0 ? actual : committed;
  if (planned < 0 || committed < 0 || actual < 0 || paid < 0) return "Budget amounts cannot be negative.";
  if (paid > payable) return "Paid amount cannot exceed the committed or actual amount.";
  if (form.status === "PAID" && payable !== paid) return "Paid items must have paid amount equal to the committed or actual amount.";
  if (form.status === "PARTIALLY_PAID" && !(paid > 0 && paid < payable)) return "Partially paid items need a payment below the committed or actual amount.";
  if ((form.status === "PLANNED" || form.status === "QUOTED") && paid > 0) return "Planned or quoted items cannot have payments recorded yet.";
  return "";
}

export function BudgetTableClientPage() {
  const { projects, project, state, message, selectProject, reload } = useActiveProject();
  const functionOptions = useFunctionOptions(project?.id);
  const [items, setItems] = useState<ProjectBudgetItem[]>([]);
  const [summary, setSummary] = useState<BudgetItemSummary | null>(null);
  const [loadFailed, setLoadFailed] = useState(false);
  const [loadedProjectId, setLoadedProjectId] = useState<string | null>(null);
  const [vendors, setVendors] = useState<ProjectVendorOption[]>([]);
  const [categories, setCategories] = useState<ProjectBudgetCategory[]>([]);
  const [form, setForm] = useState<BudgetForm>(() => ({ ...emptyForm, function_id: initialFunctionScope() }));
  const [categoryForm, setCategoryForm] = useState<CategoryForm>(emptyCategoryForm);
  const [editingCategoryId, setEditingCategoryId] = useState<string | null>(null);
  const [filters, setFilters] = useState<BudgetFilters>(() => ({ ...emptyFilters, function_id: initialFunctionScope() }));
  const [editingId, setEditingId] = useState<string | null>(null);
  const [notice, setNotice] = useState("Track planned costs, commitments, deposits, balances, and upcoming payment dates for this event.");
  const [processing, setProcessing] = useState<string | null>(null);

  useEffect(() => {
    const functionId = initialFunctionScope();
    setFilters((current) => ({ ...current, function_id: functionId }));
    setForm((current) => ({ ...current, function_id: functionId }));
  }, [project?.id]);

  const loadBudget = useCallback(async (activeProject: Project, nextFilters: BudgetFilters) => {
    const [nextItems, nextSummary, nextVendors, nextCategories] = await Promise.all([
      apiGet<ProjectBudgetItem[]>(`/projects/${activeProject.id}/budget/items${buildQuery(nextFilters)}`),
      apiGet<BudgetItemSummary>(`/projects/${activeProject.id}/budget/summary${scopeQuery(nextFilters.function_id)}`),
      apiGet<ProjectVendorOption[]>(`/projects/${activeProject.id}/vendors`),
      apiGet<ProjectBudgetCategory[]>(`/projects/${activeProject.id}/budget/categories`)
    ]);
    setItems(nextItems);
    setSummary(nextSummary);
    setLoadedProjectId(activeProject.id);
    setLoadFailed(false);
    setVendors(nextVendors);
    setCategories(nextCategories);
  }, []);

  useEffect(() => {
    if (!project) {
      setItems([]);
      setSummary(null);
      setVendors([]);
      setCategories([]);
      return;
    }
    void loadBudget(project, filters).catch((error) => {
      setLoadFailed(true);
      setItems([]);
      setSummary(null);
      setNotice(normalizeApiMessage(error));
    });
  }, [project, filters, loadBudget]);

  useEffect(() => {
    if (typeof window === "undefined") return;
    const params = new URLSearchParams(window.location.search);
    const vendorId = params.get("vendor");
    if (vendorId) setForm((current) => ({ ...current, vendor_id: vendorId }));
  }, []);

  const canManage = canEditBudget(project);
  const categoryNames = useMemo(() => [...new Set([...budgetCategories, ...categories.map((category) => category.name), ...items.map((item) => item.category).filter(Boolean)])], [categories, items]);
  const selectedCategoryId = useMemo(() => {
    if (form.category_id) return form.category_id;
    const match = categories.find((category) => category.name.toLowerCase() === form.category.trim().toLowerCase());
    return match?.id ?? null;
  }, [categories, form.category, form.category_id]);
  const amountError = validateForm(form);
  const nameError = form.name && form.name.trim().length < 2 ? "Budget item name must be at least 2 characters." : "";
  const categoryError = form.category && form.category.trim().length < 2 ? "Category must be at least 2 characters." : "";
  const canSubmit = Boolean(project && canManage && form.name.trim().length >= 2 && form.category.trim().length >= 2 && !nameError && !categoryError && !amountError && !processing);
  const committed = numericValue(form.committed_amount);
  const actual = numericValue(form.actual_amount);
  const paid = numericValue(form.paid_amount);
  const outstanding = Math.max((actual > 0 ? actual : committed) - paid, 0);
  const paidProgress = summary?.paid_percentage ?? 0;
  const committedProgress = summary?.utilization_percentage ?? 0;

  async function saveItem(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!project || !canSubmit) return;
    setProcessing(editingId ? `update-${editingId}` : "create");
    setNotice(editingId ? "Saving budget item..." : "Adding budget item...");
    try {
      if (editingId) await apiPatch<ProjectBudgetItem, BudgetPayload>(`/projects/${project.id}/budget/${editingId}`, toPayload(form, selectedCategoryId));
      else await apiPost<ProjectBudgetItem, BudgetPayload>(`/projects/${project.id}/budget`, toPayload(form, selectedCategoryId));
      setForm({ ...emptyForm, function_id: filters.function_id });
      setEditingId(null);
      setNotice(editingId ? "Budget item updated." : "Budget item added.");
      await loadBudget(project, filters);
    } catch (error) {
      setNotice(normalizeApiMessage(error));
    } finally {
      setProcessing(null);
    }
  }

  function startEdit(item: ProjectBudgetItem) {
    setEditingId(item.id);
    setForm(formFromItem(item));
  }

  function startEditCategory(category: ProjectBudgetCategory) {
    setEditingCategoryId(category.id);
    setCategoryForm({ name: category.name, description: category.description ?? "", sort_order: String(category.sort_order ?? 0) });
  }

  async function saveCategory(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!project || !canManage || categoryForm.name.trim().length < 2 || processing) return;
    const payload: CategoryPayload = { name: categoryForm.name.trim(), description: categoryForm.description.trim() || null, sort_order: Number(categoryForm.sort_order || 0) };
    setProcessing(editingCategoryId ? `category-update-${editingCategoryId}` : "category-create");
    setNotice(editingCategoryId ? "Saving category..." : "Adding category...");
    try {
      if (editingCategoryId) await apiPatch<ProjectBudgetCategory, CategoryPayload>(`/projects/${project.id}/budget/categories/${editingCategoryId}`, payload);
      else await apiPost<ProjectBudgetCategory, CategoryPayload>(`/projects/${project.id}/budget/categories`, payload);
      setCategoryForm(emptyCategoryForm);
      setEditingCategoryId(null);
      setNotice(editingCategoryId ? "Budget category updated." : "Budget category added.");
      await loadBudget(project, filters);
    } catch (error) {
      setNotice(normalizeApiMessage(error));
    } finally {
      setProcessing(null);
    }
  }

  async function deleteCategory(categoryId: string) {
    if (!project || processing || !window.confirm("Delete this budget category? Existing budget items will keep their category name.")) return;
    setProcessing(`category-delete-${categoryId}`);
    setNotice("Deleting category...");
    try {
      await apiDelete<{ status: string }>(`/projects/${project.id}/budget/categories/${categoryId}`);
      setNotice("Budget category deleted.");
      if (editingCategoryId === categoryId) {
        setEditingCategoryId(null);
        setCategoryForm(emptyCategoryForm);
      }
      await loadBudget(project, filters);
    } catch (error) {
      setNotice(normalizeApiMessage(error));
    } finally {
      setProcessing(null);
    }
  }

  async function deleteItem(itemId: string) {
    if (!project || processing || !window.confirm("Delete this budget item?")) return;
    setProcessing(`delete-${itemId}`);
    setNotice("Deleting budget item...");
    try {
      await apiDelete<{ status: string }>(`/projects/${project.id}/budget/${itemId}`);
      setNotice("Budget item deleted.");
      await loadBudget(project, filters);
    } catch (error) {
      setNotice(normalizeApiMessage(error));
    } finally {
      setProcessing(null);
    }
  }

  if (state !== "ready") return <EventWorkspaceGuard state={state} message={message} projects={projects} onSelect={selectProject} onCreated={() => void reload()} />;
  if (!project) return <StateBlock title="Choose an event" message="Open an event to manage its budget." />;
  if (!summary || loadedProjectId !== project.id) return <><EventScopedHeader projects={projects} project={project} onSelect={selectProject} /><WorkspaceDataState failed={loadFailed} /></>;

  return (
    <>
      <EventScopedHeader projects={projects} project={project} onSelect={selectProject} />
      {filters.function_id ? <p className="badge softBadge">Showing {functionOptions.find((item) => item.id === filters.function_id)?.name ?? "selected function"}</p> : null}
      <section className="grid fourColumns">
        <article className="metric"><span>Planned</span><strong className="metricMoney">{formatMoney(summary?.total_planned ?? 0, summary?.currency)}</strong><p>{summary?.total_items ?? 0} budget item{summary?.total_items === 1 ? "" : "s"}</p></article>
        <article className="metric"><span>Committed</span><strong className="metricMoney">{formatMoney(summary?.total_committed ?? 0, summary?.currency)}</strong><p>{committedProgress}% of planned budget committed</p></article>
        <article className="metric"><span>Paid</span><strong className="metricMoney">{formatMoney(summary?.total_paid ?? 0, summary?.currency)}</strong><p>{paidProgress}% of committed costs cleared</p></article>
        <article className="metric"><span>Outstanding</span><strong className="metricMoney">{formatMoney(summary?.total_outstanding ?? 0, summary?.currency)}</strong><p>{summary?.overdue_items ?? 0} overdue · {summary?.upcoming_payments_count ?? 0} upcoming</p></article>
      </section>

      <section className="grid twoColumns budgetOverviewGrid">
        <article className="panel resourceCard overviewPanel">
          <p className="eyebrow">Budget overview</p>
          <h2>Financial readiness</h2>
          {summary && summary.total_items > 0 ? (
            <div className="stack">
              <div>
                <p className="helperText">Paid progress</p>
                <div className="progressTrack" aria-label="Budget paid progress"><div className="progressFill" style={{ width: `${Math.min(paidProgress, 100)}%` }} /></div>
                <p>{formatMoney(summary.total_paid, summary.currency)} paid of {formatMoney(summary.total_committed, summary.currency)} committed.</p>
              </div>
              <div>
                <p className="helperText">Category breakdown</p>
                <div className="budgetBreakdown">
                  {summary.category_breakdown.map((category) => <div key={category.category}>
                    <strong>{category.category}</strong>
                    <span>{formatMoney(category.committed_amount, summary.currency)} committed</span>
                    <span>{formatMoney(category.outstanding_amount, summary.currency)} open</span>
                  </div>)}
                </div>
              </div>
              <p>Actuals recorded: {formatMoney(summary.total_actual, summary.currency)}{numericValue(summary.variance_amount) ? ` · variance ${formatMoney(summary.variance_amount, summary.currency)}` : ""}</p>
              {summary.upcoming_payments.length ? (
                <div className="attentionList">
                  {summary.upcoming_payments.map((payment) => (
                    <div className="attentionItem" key={payment.id}>
                      <strong>{payment.name}</strong>
                      <span>{formatMoney(payment.outstanding_amount, payment.currency)} due on {payment.due_date}</span>
                    </div>
                  ))}
                </div>
              ) : <p>No upcoming unpaid balances are visible yet.</p>}
            </div>
          ) : <p>Start adding venues, decor, catering, attire, and other planning costs to see progress and upcoming balances here.</p>}
        </article>

        <article className="panel actionPanel">
          <p className="eyebrow">Budget categories</p>
          <h2>Organize event costs</h2>
          {canManage ? (
            <details className="categoryEditor" open={editingCategoryId ? true : undefined}>
            <summary>{editingCategoryId ? "Edit category" : "Add category"}</summary>
            <form className="stack" onSubmit={saveCategory}>
              <label className="formField">Category name<input value={categoryForm.name} onChange={(event) => setCategoryForm((current) => ({ ...current, name: event.target.value }))} placeholder="Photography & Video" /></label>
              <div className="grid twoColumns compactGrid">
                <label className="formField">Description<input value={categoryForm.description} onChange={(event) => setCategoryForm((current) => ({ ...current, description: event.target.value }))} placeholder="Optional planning note" /></label>
                <label className="formField">Sort order<input inputMode="numeric" value={categoryForm.sort_order} onChange={(event) => setCategoryForm((current) => ({ ...current, sort_order: event.target.value }))} /></label>
              </div>
              <div className="buttonRow">
                <button className="primaryButton" data-icon="+" disabled={Boolean(processing) || categoryForm.name.trim().length < 2} type="submit">{editingCategoryId ? "Save category" : "Add category"}</button>
                {editingCategoryId ? <button className="ghostButton" data-icon="×" disabled={Boolean(processing)} type="button" onClick={() => { setEditingCategoryId(null); setCategoryForm(emptyCategoryForm); }}>Cancel</button> : null}
              </div>
            </form>
            </details>
          ) : <p>You can view budget categories, but editing is not enabled for your event role.</p>}
          <div className="budgetCategoryList">
            {categories.map((category) => (
              <div key={category.id}>
                <strong>{category.name}</strong>
                <span>{canManage ? <button className="inlineLinkButton" type="button" onClick={() => startEditCategory(category)}>Edit</button> : null}
                {canManage ? <button className="inlineLinkButton dangerText" type="button" onClick={() => void deleteCategory(category.id)}>Delete</button> : null}</span>
              </div>
            ))}
            {!categories.length ? <span className="helperText">No saved categories yet. You can still use common event categories or add your own.</span> : null}
          </div>
        </article>
      </section>

      <section className="budgetCompose">
        <article className="panel actionPanel">
          <details className="workspaceDisclosure" open={editingId ? true : undefined}>
          <summary>{editingId ? "Edit budget item" : "Add budget item"} <span>Record a cost or payment</span></summary>
          {canManage ? (
            <form className="stack" onSubmit={saveItem}>
              <label className="formField">Item name<input value={form.name} onChange={(event) => setForm((current) => ({ ...current, name: event.target.value }))} placeholder="Reception catering" aria-invalid={Boolean(nameError)} />{nameError ? <span className="errorText">{nameError}</span> : <span className="helperText">Required. Use a name your planning team will recognize.</span>}</label>
              <div className="grid twoColumns compactGrid">
                <FunctionScopeSelect options={functionOptions} value={form.function_id} onChange={(value) => setForm((current) => ({ ...current, function_id: value }))} />
                <label className="formField">Category<input list="budget-categories" value={form.category} onChange={(event) => setForm((current) => ({ ...current, category: event.target.value, category_id: categories.find((category) => category.name === event.target.value)?.id ?? "" }))} placeholder="Catering" aria-invalid={Boolean(categoryError)} />{categoryError ? <span className="errorText">{categoryError}</span> : null}</label>
                <label className="formField">Vendor<select value={form.vendor_id} onChange={(event) => setForm((current) => ({ ...current, vendor_id: event.target.value }))}><option value="">No vendor linked</option>{vendors.map((vendor) => <option key={vendor.id} value={vendor.id}>{vendor.name} · {vendorCategoryLabel(vendor.category)}</option>)}</select><span className="helperText">Link this cost to an event vendor so the vendor page can summarize payments and balances.</span></label>
              </div>
              <datalist id="budget-categories">{categoryNames.map((category) => <option key={category} value={category} />)}</datalist>
              <label className="formField">Description<textarea value={form.description} onChange={(event) => setForm((current) => ({ ...current, description: event.target.value }))} placeholder="What is included in this cost?" /></label>
              <div className="grid twoColumns compactGrid">
                <label className="formField">Planned amount<input inputMode="decimal" value={form.planned_amount} onChange={(event) => setForm((current) => ({ ...current, planned_amount: event.target.value }))} /></label>
                <label className="formField">Committed amount<input inputMode="decimal" value={form.committed_amount} onChange={(event) => setForm((current) => ({ ...current, committed_amount: event.target.value }))} /></label>
              </div>
              <div className="grid twoColumns compactGrid">
                <label className="formField">Actual amount<input inputMode="decimal" value={form.actual_amount} onChange={(event) => setForm((current) => ({ ...current, actual_amount: event.target.value }))} /><span className="helperText">Use when the final cost differs from the committed amount.</span></label>
                <label className="formField">Paid amount<input inputMode="decimal" value={form.paid_amount} onChange={(event) => setForm((current) => ({ ...current, paid_amount: event.target.value }))} aria-invalid={Boolean(amountError)} /><span className="helperText">Outstanding: {formatMoney(outstanding, form.currency)}</span>{amountError ? <span className="errorText">{amountError}</span> : null}</label>
              </div>
              <div className="grid twoColumns compactGrid">
                <label className="formField">Due date<input type="date" value={form.due_date} onChange={(event) => setForm((current) => ({ ...current, due_date: event.target.value }))} /></label>
                <label className="formField">Currency<input value={form.currency} onChange={(event) => setForm((current) => ({ ...current, currency: event.target.value.toUpperCase() }))} maxLength={3} /></label>
              </div>
              <label className="formField">Status<select value={form.status} onChange={(event) => setForm((current) => ({ ...current, status: event.target.value as BudgetStatus }))}>{budgetStatuses.map((status) => <option key={status.value} value={status.value}>{status.label}</option>)}</select><span className="helperText">{statusHint(form.status)}</span></label>
              <label className="formField">Notes<textarea value={form.notes} onChange={(event) => setForm((current) => ({ ...current, notes: event.target.value }))} placeholder="Payment details, committee notes, or follow-up reminders." /></label>
              <div className="buttonRow">
                <button className="primaryButton" data-icon="✓" disabled={!canSubmit} type="submit">{processing?.startsWith("update") ? "Saving..." : editingId ? "Save changes" : "Add item"}</button>
                {editingId ? <button className="ghostButton" data-icon="×" disabled={Boolean(processing)} type="button" onClick={() => { setEditingId(null); setForm(emptyForm); }}>Cancel</button> : null}
              </div>
            </form>
          ) : <p>You can view this budget, but editing is not enabled for your event role.</p>}
          <p>{notice}</p>
          </details>
        </article>
      </section>

      <section className="panel tablePanel budgetRegister">
        <div className="sectionHeaderRow">
          <div><p className="eyebrow">Budget register</p><h2>Cost items</h2></div>
          <div className="buttonRow"><button className="ghostButton" data-icon="↺" type="button" onClick={() => setFilters(emptyFilters)}>Clear filters</button></div>
        </div>
        <div className="budgetFilters">
          <label className="formField">Search<input value={filters.search} onChange={(event) => setFilters((current) => ({ ...current, search: event.target.value }))} placeholder="Search item, category, notes" /></label>
          <details className="budgetFilterDetails" open={Boolean(filters.category || filters.function_id || filters.status || filters.payment_filter || filters.vendor_id || filters.overdue) || undefined}>
            <summary>More filters</summary>
            <div className="filterGrid">
          <FunctionScopeSelect filter options={functionOptions} value={filters.function_id} onChange={(value) => setFilters((current) => ({ ...current, function_id: value }))} />
          <label className="formField">Category<select value={filters.category} onChange={(event) => setFilters((current) => ({ ...current, category: event.target.value }))}><option value="">All categories</option>{categoryNames.map((category) => <option key={category} value={category}>{category}</option>)}</select></label>
          <label className="formField">Status<select value={filters.status} onChange={(event) => setFilters((current) => ({ ...current, status: event.target.value }))}><option value="">All statuses</option>{budgetStatuses.map((status) => <option key={status.value} value={status.value}>{status.label}</option>)}</select></label>
          <label className="formField">Payment<select value={filters.payment_filter} onChange={(event) => setFilters((current) => ({ ...current, payment_filter: event.target.value }))}><option value="">All payments</option><option value="paid">Paid</option><option value="unpaid">Unpaid balance</option></select></label>
          <label className="formField">Vendor<select value={filters.vendor_id} onChange={(event) => setFilters((current) => ({ ...current, vendor_id: event.target.value }))}><option value="">All vendors</option>{vendors.map((vendor) => <option key={vendor.id} value={vendor.id}>{vendor.name}</option>)}</select></label>
          <label className="formField checkboxField"><input checked={filters.overdue} onChange={(event) => setFilters((current) => ({ ...current, overdue: event.target.checked }))} type="checkbox" /> Overdue only</label>
            </div>
          </details>
        </div>
        <div className="tableScroller">
          <table className="dataTable">
            <thead><tr><th>Item</th><th>Vendor</th><th>Status</th><th>Planned</th><th>Paid</th><th>Outstanding</th><th>Due</th><th>Actions</th></tr></thead>
            <tbody>
              {items.map((item) => (
                <tr key={item.id}>
                  <td data-label="Item"><strong>{item.name}</strong><small>{functionOptions.find((option) => option.id === item.function_id)?.name ?? "Event-wide"} · {item.category}{item.description ? ` · ${item.description}` : ""}</small>{item.booking_id ? <small>From an approved quotation</small> : null}
                    <details className="costDetails"><summary>Cost breakdown</summary><small>Committed: {formatMoney(item.committed_amount, item.currency)}</small><small>Actual: {formatMoney(item.actual_amount, item.currency)}</small></details>
                  </td>
                  <td data-label="Vendor">{item.vendor_id && item.vendor_name ? <Link href={`/vendors?project=${project.id}`}>{item.vendor_name}</Link> : "Not linked"}</td>
                  <td data-label="Status"><span className={item.status === "PAID" ? "badge successBadge" : item.is_overdue ? "badge warningBadge" : "badge softBadge"}>{statusLabel(item.status)}</span></td>
                  <td data-label="Planned">{formatMoney(item.planned_amount, item.currency)}</td>
                  <td data-label="Paid">{formatMoney(item.paid_amount, item.currency)}</td>
                  <td data-label="Outstanding">{formatMoney(item.outstanding_amount, item.currency)}</td>
                  <td data-label="Due">{item.due_date ?? "Not set"}</td>
                  <td data-label="Actions"><div className="buttonRow tableActions"><button className="ghostButton" data-icon="✎" disabled={!canManage || Boolean(processing)} type="button" onClick={() => startEdit(item)}>Edit</button>{!item.booking_id ? <button className="ghostButton danger" data-icon="−" disabled={!canManage || Boolean(processing)} type="button" onClick={() => void deleteItem(item.id)}>{processing === `delete-${item.id}` ? "Deleting..." : "Delete"}</button> : null}</div></td>
                </tr>
              ))}
              {!items.length ? <tr><td colSpan={8}>No matching budget items. Adjust your filters or add a cost to get started.</td></tr> : null}
            </tbody>
          </table>
        </div>
      </section>
    </>
  );
}
