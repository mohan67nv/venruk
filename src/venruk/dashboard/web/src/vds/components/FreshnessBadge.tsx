"use client";

import React from "react";

export interface DataFreshness {
  computed_at: string;
  age_seconds: number;
  status: "fresh" | "warn" | "stale";
}

function formatAge(seconds: number): string {
  if (seconds < 60) return `${seconds}s ago`;
  if (seconds < 3600) return `${Math.floor(seconds / 60)}m ago`;
  if (seconds < 86400) return `${Math.floor(seconds / 3600)}h ago`;
  return `${Math.floor(seconds / 86400)}d ago`;
}

const STATUS_STYLE: Record<DataFreshness["status"], { color: string; prefix: string }> = {
  fresh: { color: "var(--color-status-good)", prefix: "" },
  warn: { color: "var(--color-status-warn)", prefix: "⚠ Stale — " },
  stale: { color: "var(--color-status-critical)", prefix: "⛔ Very stale — " },
};

export default function FreshnessBadge({ freshness }: { freshness: DataFreshness }) {
  const age = formatAge(freshness.age_seconds);
  const cfg = STATUS_STYLE[freshness.status];
  const label =
    freshness.status === "fresh"
      ? `As of ${age}`
      : `${cfg.prefix}as of ${age}`;

  return (
    <span
      style={{
        display: "inline-flex",
        alignItems: "center",
        gap: "0.35rem",
        fontSize: "0.72rem",
        fontWeight: 500,
        padding: "0.15rem 0.5rem",
        borderRadius: "999px",
        border: `1px solid color-mix(in srgb, ${cfg.color} 34%, transparent)`,
        color: cfg.color,
        background: `color-mix(in srgb, ${cfg.color} 8%, transparent)`,
        whiteSpace: "nowrap",
      }}
      title={`Snapshot computed at ${freshness.computed_at}`}
    >
      {label}
    </span>
  );
}
