"use client";

import React, { memo } from "react";

const CONFIDENCE_CONFIG: Record<string, { label: string; color: string }> = {
  high:   { label: "High confidence",   color: "var(--color-status-good)" },
  medium: { label: "Medium confidence", color: "var(--color-status-medium)" },
  low:    { label: "Low confidence",    color: "var(--color-status-warn)" },
};

interface ConfidenceBadgeProps {
  level: string;
}

function ConfidenceBadge({ level }: ConfidenceBadgeProps) {
  const key = level.toLowerCase();
  const cfg = CONFIDENCE_CONFIG[key] ?? CONFIDENCE_CONFIG.medium;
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
      aria-label={cfg.label}
    >
      ◎ {cfg.label}
    </span>
  );
}

export default memo(ConfidenceBadge);
