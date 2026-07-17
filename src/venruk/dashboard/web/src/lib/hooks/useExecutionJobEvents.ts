"use client";

import { useQueryClient } from "@tanstack/react-query";
import { useEffect, useRef, useState } from "react";

const PATCH_SSE_URL = "/v1/api/workspace/events/patches";
const MAX_BACKOFF_MS = 30_000;
const POLL_MS = 5_000;

export type ExecutionJobEvent = {
  event_type?: string;
  remediation_id?: string;
  finding_id?: string;
  state?: string;
};

export type ExecutionJobConnection = {
  connected: boolean;
  lastEventAt: string | null;
  lastEvent: ExecutionJobEvent | null;
};

const IDLE: ExecutionJobConnection = {
  connected: false,
  lastEventAt: null,
  lastEvent: null,
};

function parsePatchEvent(raw: string): ExecutionJobEvent | null {
  try {
    return JSON.parse(raw) as ExecutionJobEvent;
  } catch {
    return null;
  }
}

/** Subscribe to remediation patch SSE with polling fallback for queue refresh. */
export function useExecutionJobEvents(active: boolean): ExecutionJobConnection {
  const queryClient = useQueryClient();
  const [state, setState] = useState<ExecutionJobConnection>(IDLE);
  const activeRef = useRef(active);
  activeRef.current = active;

  const invalidateExecution = () => {
    void queryClient.invalidateQueries({ queryKey: ["execution", "remediation"] });
    void queryClient.invalidateQueries({ queryKey: ["execution", "validation"] });
  };

  useEffect(() => {
    let source: EventSource | null = null;
    let retryMs = 1_000;
    let disposed = false;
    let retryTimer: number | null = null;
    let pollTimer: number | null = null;

    const connect = () => {
      if (disposed) {
        return;
      }
      source = new EventSource(PATCH_SSE_URL);

      const handlePayload = (raw: string) => {
        const event = parsePatchEvent(raw);
        if (!event) {
          return;
        }
        retryMs = 1_000;
        setState({
          connected: true,
          lastEventAt: new Date().toISOString(),
          lastEvent: event,
        });
        if (String(event.event_type ?? "").startsWith("remediation.")) {
          invalidateExecution();
        }
      };

      source.addEventListener("workspace.patch", (message) => handlePayload(message.data));
      source.onmessage = (message) => handlePayload(message.data);
      source.onopen = () => {
        setState((prev) => ({ ...prev, connected: true }));
      };
      source.onerror = () => {
        setState((prev) => ({ ...prev, connected: false }));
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

    pollTimer = window.setInterval(() => {
      if (activeRef.current) {
        invalidateExecution();
      }
    }, POLL_MS);

    return () => {
      disposed = true;
      if (retryTimer !== null) {
        window.clearTimeout(retryTimer);
      }
      if (pollTimer !== null) {
        window.clearInterval(pollTimer);
      }
      source?.close();
    };
  }, [queryClient]);

  return state;
}
