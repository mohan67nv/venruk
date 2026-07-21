"use client";

import React, { memo } from "react";

const EVIDENCE_CONFIG: Record<string, { label: string; color: string }> = {
  high:   { label: "High evidence",   color: "var(--color-status-good)" },
  medium: { label: "Medium evidence", color: "var(--color-status-medium)" },
  low:    { label: "Low evidence",    color: "var(--color-status-warn)" },
  none:   { label: "No evidence",     color: "var(--color-status-unknown)" },
};

interface EvidenceBadgeProps {
  level: string;
  refs?: string[];
}

function EvidenceBadge({ level, refs }: EvidenceBadgeProps) {
  const key = level.toLowerCase();
  const cfg = EVIDENCE_CONFIG[key] ?? EVIDENCE_CONFIG.none;
  const title = refs?.length ? `Evidence: ${refs.join(", ")}` : cfg.label;
  return (
    <span
      style={{
        display: "inline-flex",
        alignItems: "center",
        gap: "0.25rem",
        fontSize: "0.7rem",
        padding: "0.12rem 0.4rem",
        borderRadius: "999px",
        border: "1px solid",
        borderColor: `color-mix(in srgb, ${cfg.color} 28%, transparent)`,
        color: cfg.color,
        fontWeight: 500,
      }}
      title={title}
      aria-label={cfg.label}
    >
      ◈ {cfg.label}
    </span>
  );
}

export default memo(EvidenceBadge);
