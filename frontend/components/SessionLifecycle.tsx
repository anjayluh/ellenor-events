"use client";

import { useEffect } from "react";
import { startSessionLifecycle } from "../lib/api";

export function SessionLifecycle() {
  useEffect(() => startSessionLifecycle(), []);
  return null;
}
