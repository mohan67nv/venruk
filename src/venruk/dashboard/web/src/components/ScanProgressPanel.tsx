"use client";

import React from "react";

import type { ScanProgressState } from "@/lib/hooks/useScanEvents";

interface ScanProgressPanelProps {
  progress: ScanProgressState;
}

function stageLabel(stage: string | null, status: ScanProgressState["status"]): string {
  if (status === "completed") {
    return "Complete";
  }
  if (status === "failed") {
    return "Failed";
  }
  if (!stage) {
    return "Queued";
  }
  return stage.replace(/_/g, " ");
}

export default function ScanProgressPanel({ progress }: ScanProgressPanelProps) {
  if (progress.status === "idle") {
    return null;
  }

  const pct = progress.progressPct ?? (progress.status === "running" ? null : progress.status === "completed" ? 100 : 0);

  return (
    <div
      className="scan-progress-panel"
      role="status"
      aria-live="polite"
      style={{
        display: "flex",
        alignItems: "center",
        gap: "0.75rem",
        padding: "0.35rem 0.75rem",
        borderRadius: "var(--radius-sm, 6px)",
        border: "1px solid var(--border-subtle, rgba(255,255,255,0.1))",
        background: "var(--surface-highlight, rgba(255,255,255,0.04))",
        fontSize: "0.75rem",
        minWidth: "12rem",
      }}
    >
      <span style={{ fontWeight: 600 }}>
        {progress.status === "failed" ? "Scan failed" : progress.status === "completed" ? "Scan complete" : "Scanning"}
      </span>
      <span className="text-muted">{stageLabel(progress.stage, progress.status)}</span>
      {pct !== null ? (
        <span className="text-muted" style={{ fontVariantNumeric: "tabular-nums" }}>
          {Math.round(pct)}%
        </span>
      ) : null}
      {progress.status === "running" ? (
        <span
          aria-hidden="true"
          style={{
            width: "0.75rem",
            height: "0.75rem",
            borderRadius: "50%",
            border: "2px solid var(--primary-default, #6366f1)",
            borderTopColor: "transparent",
            animation: "spin 0.8s linear infinite",
          }}
        />
      ) : null}
    </div>
  );
}
