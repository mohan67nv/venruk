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
  fresh: { color: "#1D9E75", prefix: "" },
  warn: { color: "#BA7517", prefix: "⚠ Stale — " },
  stale: { color: "#E24B4A", prefix: "⛔ Very stale — " },
};

export default function FreshnessBadge({
  freshness,
  onScan,
}: {
  freshness: DataFreshness;
  onScan?: () => void;
}) {
  const age = formatAge(freshness.age_seconds);
  const cfg = STATUS_STYLE[freshness.status];
  const label =
    freshness.status === "stale"
      ? `${cfg.prefix}as of ${age}`
      : freshness.status === "warn"
        ? `${cfg.prefix}as of ${age}`
        : `As of ${age}`;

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
        border: `1px solid ${cfg.color}55`,
        color: cfg.color,
        background: `${cfg.color}11`,
        whiteSpace: "nowrap",
      }}
      title={`Snapshot computed at ${freshness.computed_at}`}
    >
      {label}
      {freshness.status === "stale" && onScan ? (
        <button
          type="button"
          onClick={onScan}
          style={{
            border: "none",
            background: "transparent",
            color: cfg.color,
            fontSize: "0.72rem",
            fontWeight: 600,
            cursor: "pointer",
            padding: 0,
            textDecoration: "underline",
          }}
        >
          Scan now
        </button>
      ) : null}
    </span>
  );
}
