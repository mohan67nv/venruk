"use client";

import React, { memo } from "react";

const EVIDENCE_CONFIG: Record<string, { label: string; color: string }> = {
  high:   { label: "High evidence",   color: "#1D9E75" },
  medium: { label: "Medium evidence", color: "#534AB7" },
  low:    { label: "Low evidence",    color: "#BA7517" },
  none:   { label: "No evidence",     color: "#888888" },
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
        borderColor: `${cfg.color}44`,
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
