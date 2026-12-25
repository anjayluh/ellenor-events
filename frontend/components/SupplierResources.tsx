"use client";

import Link from "next/link";
import { FormEvent, useCallback, useEffect, useState } from "react";
import { apiGet, apiPost, apiUpload } from "../lib/api";
import type { Project } from "../lib/types";

type Task = { id: string; title: string; status: string };
type FileRecord = { id: string; original_filename: string; category: string };

export function SupplierResources({ project, vendorId }: { project: Project; vendorId: string }) {
  const admin = ["OWNER", "PARTNER", "COMMITTEE_CHAIR"].includes(project.role ?? "");
  const canTask = admin || project.permissions?.includes("tasks.manage");
  const canDocument = admin || project.permissions?.includes("documents.manage");
  const [tasks, setTasks] = useState<Task[] | null>(null);
  const [files, setFiles] = useState<FileRecord[] | null>(null);
  const [fileUnavailable, setFileUnavailable] = useState(false);
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);
  const load = useCallback(async () => {
    const query = `project_vendor_id=${vendorId}`;
    await Promise.all([
      apiGet<Task[]>(`/projects/${project.id}/tasks?${query}`).then(setTasks).catch(() => setNotice("Could not load supplier tasks.")),
      apiGet<FileRecord[]>(`/projects/${project.id}/documents?${query}`).then(setFiles).catch(() => setFileUnavailable(true)),
    ]);
  }, [project.id, vendorId]);
  useEffect(() => { void load(); }, [load]);

  async function submit(event: FormEvent<HTMLFormElement>, kind: "task" | "file") {
    event.preventDefault();
    const element = event.currentTarget;
    const form = new FormData(element);
    setBusy(true);
    try {
      if (kind === "task") {
        await apiPost(`/projects/${project.id}/tasks`, { title: form.get("title"), category: "VENDORS", project_vendor_id: vendorId });
      } else {
        form.append("project_vendor_id", vendorId);
        form.append("category", "QUOTATION");
        await apiUpload(`/projects/${project.id}/documents`, form);
      }
      element.reset();
      setNotice(kind === "task" ? "Supplier task created." : "Quotation file uploaded.");
      await load();
    } catch (error) { setNotice(error instanceof Error ? error.message : "Could not save the resource."); }
    finally { setBusy(false); }
  }

  return <section className="stack">
    <h3>Related planning</h3>
    {notice ? <p role="status">{notice}</p> : null}
    <div><strong>Tasks</strong>{tasks?.length ? <ul>{tasks.map((task) => <li key={task.id}>{task.title} · {task.status}</li>)}</ul> : <p>{tasks ? "No linked tasks." : "Loading tasks…"}</p>}
      <Link href={`/tasks?project=${project.id}`}>Open checklist</Link></div>
    {canTask ? <form className="stack" onSubmit={(event) => void submit(event, "task")}>
      <label className="formField">Follow-up task<input name="title" minLength={3} maxLength={180} required /></label>
      <button className="secondaryButton" disabled={busy} type="submit">Create task</button>
    </form> : null}
    <div><strong>Documents</strong>{fileUnavailable ? <p>Documents are unavailable for this account.</p> : files?.length ? <ul>{files.map((file) => <li key={file.id}>{file.original_filename} · {file.category}</li>)}</ul> : <p>{files ? "No linked documents." : "Loading documents…"}</p>}
      <Link href={`/documents?project=${project.id}`}>Open event documents</Link></div>
    {canDocument ? <form className="stack" onSubmit={(event) => void submit(event, "file")}>
      <label className="formField">Quotation file<input name="file" type="file" required /></label>
      <button className="secondaryButton" disabled={busy} type="submit">Upload quotation</button>
    </form> : null}
  </section>;
}
