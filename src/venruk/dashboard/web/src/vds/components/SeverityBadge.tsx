"use client";

import React, { memo } from "react";

const SEVERITY_CONFIG: Record<string, { symbol: string; color: string }> = {
  blocker:  { symbol: "⬤", color: "var(--color-status-critical)" },
  critical: { symbol: "●", color: "var(--color-status-critical)" },
  high:     { symbol: "▲", color: "var(--color-status-warn)" },
  medium:   { symbol: "◆", color: "var(--color-status-medium)" },
  low:      { symbol: "─", color: "var(--color-status-low)" },
  bad:      { symbol: "●", color: "var(--color-status-bad)" },
  warn:     { symbol: "▲", color: "var(--color-status-warn)" },
  good:     { symbol: "✓", color: "var(--color-status-good)" },
};

interface SeverityBadgeProps {
  severity: string;
  label?: string;
}

function SeverityBadge({ severity, label }: SeverityBadgeProps) {
  const key = severity.toLowerCase();
  const cfg = SEVERITY_CONFIG[key] ?? { symbol: "◆", color: "var(--color-status-medium)" };
  return (
    <span
      style={{
        display: "inline-flex",
        alignItems: "center",
        gap: "0.25rem",
        fontSize: "0.75rem",
        padding: "0.15rem 0.45rem",
        borderRadius: "999px",
        border: "1px solid",
        borderColor: `color-mix(in srgb, ${cfg.color} 28%, transparent)`,
        color: cfg.color,
        fontWeight: 500,
      }}
      title={label ?? severity}
      aria-label={`${label ?? severity} severity`}
    >
      <span aria-hidden="true">{cfg.symbol}</span>
      {label ?? severity}
    </span>
  );
}

export default memo(SeverityBadge);
