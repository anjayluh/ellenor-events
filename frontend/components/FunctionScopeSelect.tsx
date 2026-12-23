"use client";

import { useEffect, useState } from "react";
import { apiGet } from "../lib/api";
import type { EventFunction } from "../lib/event-functions";

export function useFunctionOptions(projectId?: string) {
  const [options, setOptions] = useState<EventFunction[]>([]);
  useEffect(() => {
    let active = true;
    setOptions([]);
    if (projectId) void apiGet<EventFunction[]>(`/projects/${projectId}/functions`)
      .then((items) => { if (active) setOptions(items); })
      .catch(() => { if (active) setOptions([]); });
    return () => { active = false; };
  }, [projectId]);
  return options;
}

export function initialFunctionScope() {
  if (typeof window === "undefined") return "";
  const value = new URLSearchParams(window.location.search).get("function");
  return value && /^[a-f0-9-]{36}$/i.test(value) ? value : "";
}

export function scopeQuery(functionId: string) {
  return functionId ? `?function_id=${encodeURIComponent(functionId)}` : "";
}

export function FunctionScopeSelect({ options, value, onChange, filter = false }: {
  options: EventFunction[];
  value: string;
  onChange: (value: string) => void;
  filter?: boolean;
}) {
  if (!options.length && !value) return null;
  return <label className="formField">
    {filter ? "Show by function" : "Function"}
    <select value={value} onChange={(event) => onChange(event.target.value)}>
      <option value="">{filter ? "Whole event" : "Event-wide"}</option>
      {value && !options.some((item) => item.id === value) ? <option value={value}>Selected function</option> : null}
      {options.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
    </select>
  </label>;
}
