"use client";

import { useEffect, useRef, useState } from "react";

const SCAN_SSE_URL = "/api/workspace/events/scan";
const MAX_BACKOFF_MS = 30_000;

export type ScanLifecycleEvent = {
  event_type: string;
  scan_id: string;
  repo_id: string;
  tenant_id: string;
  timestamp: string;
  stage?: string | null;
  progress_pct?: number | null;
  metadata?: Record<string, string>;
};

export type ScanProgressState = {
  active: boolean;
  scanId: string | null;
  repoId: string | null;
  stage: string | null;
  progressPct: number | null;
  status: "idle" | "running" | "completed" | "failed";
  lastEventAt: string | null;
  errorMessage: string | null;
};

const IDLE_STATE: ScanProgressState = {
  active: false,
  scanId: null,
  repoId: null,
  stage: null,
  progressPct: null,
  status: "idle",
  lastEventAt: null,
  errorMessage: null,
};

function parseScanEvent(raw: string): ScanLifecycleEvent | null {
  try {
    return JSON.parse(raw) as ScanLifecycleEvent;
  } catch {
    return null;
  }
}

function applyScanEvent(prev: ScanProgressState, event: ScanLifecycleEvent): ScanProgressState {
  const base = {
    ...prev,
    scanId: event.scan_id,
    repoId: event.repo_id,
    stage: event.stage ?? prev.stage,
    progressPct: event.progress_pct ?? prev.progressPct,
    lastEventAt: event.timestamp,
    errorMessage: event.metadata?.error ?? prev.errorMessage,
  };

  switch (event.event_type) {
    case "scan.started":
      return { ...base, active: true, status: "running", stage: event.stage ?? "starting", progressPct: 0 };
    case "scan.stage.completed":
      return { ...base, active: true, status: "running" };
    case "scan.completed":
      return {
        ...base,
        active: false,
        status: "completed",
        stage: "complete",
        progressPct: 100,
      };
    case "scan.failed":
      return {
        ...base,
        active: false,
        status: "failed",
        stage: "failed",
        errorMessage: event.metadata?.error ?? "Scan failed",
      };
    default:
      return prev;
  }
}

/** Subscribe to scan lifecycle SSE — queued → running → complete. */
export function useScanEvents(): ScanProgressState {
  const [state, setState] = useState<ScanProgressState>(IDLE_STATE);
  const stateRef = useRef(state);
  stateRef.current = state;

  useEffect(() => {
    let source: EventSource | null = null;
    let retryMs = 1_000;
    let disposed = false;
    let retryTimer: number | null = null;
    let clearTimer: number | null = null;

    const scheduleIdleReset = () => {
      if (clearTimer !== null) {
        window.clearTimeout(clearTimer);
      }
      clearTimer = window.setTimeout(() => {
        if (!disposed && (stateRef.current.status === "completed" || stateRef.current.status === "failed")) {
          setState(IDLE_STATE);
        }
      }, 8_000);
    };

    const connect = () => {
      if (disposed) {
        return;
      }
      source = new EventSource(SCAN_SSE_URL);
      const handlePayload = (raw: string) => {
        const event = parseScanEvent(raw);
        if (!event) {
          return;
        }
        retryMs = 1_000;
        setState((prev) => {
          const next = applyScanEvent(prev, event);
          if (next.status === "completed" || next.status === "failed") {
            scheduleIdleReset();
          }
          return next;
        });
      };

      source.addEventListener("scan.started", (message) => handlePayload(message.data));
      source.addEventListener("scan.stage.completed", (message) => handlePayload(message.data));
      source.addEventListener("scan.completed", (message) => handlePayload(message.data));
      source.addEventListener("scan.failed", (message) => handlePayload(message.data));
      source.onmessage = (message) => handlePayload(message.data);
      source.onerror = () => {
        source?.close();
        source = null;
        if (disposed) {
          return;
        }
        retryTimer = window.setTimeout(() => {
          retryMs = Math.min(retryMs * 2, MAX_BACKOFF_MS);
          connect();
        }, retryMs);
      };
    };

    connect();

    return () => {
      disposed = true;
      if (retryTimer !== null) {
        window.clearTimeout(retryTimer);
      }
      if (clearTimer !== null) {
        window.clearTimeout(clearTimer);
      }
      source?.close();
    };
  }, []);

  return state;
}
