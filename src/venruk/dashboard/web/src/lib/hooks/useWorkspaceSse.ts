"use client";

import { useEffect, useRef } from "react";

const PATCH_SSE_URL = "/v1/api/workspace/events/patches";
const MAX_BACKOFF_MS = 30_000;

/**
 * Sprint 5 — subscribe to workspace patch SSE (G-P0-07).
 * Invokes onPatch when the server pushes projection updates.
 */
export function useWorkspaceSse(onPatch: () => void): void {
  const onPatchRef = useRef(onPatch);
  onPatchRef.current = onPatch;

  useEffect(() => {
    let source: EventSource | null = null;
    let retryMs = 1_000;
    let disposed = false;
    let retryTimer: number | null = null;

    const connect = () => {
      if (disposed) {
        return;
      }
      source = new EventSource(PATCH_SSE_URL);
      source.onmessage = () => {
        retryMs = 1_000;
        onPatchRef.current();
      };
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
      source?.close();
    };
  }, []);
}
