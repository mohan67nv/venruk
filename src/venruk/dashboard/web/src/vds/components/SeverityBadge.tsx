"use client";

import React, { memo } from "react";

const SEVERITY_CONFIG: Record<string, { symbol: string; color: string }> = {
  blocker:  { symbol: "⬤", color: "#E24B4A" },
  critical: { symbol: "●", color: "#E24B4A" },
  high:     { symbol: "▲", color: "#BA7517" },
  medium:   { symbol: "◆", color: "#534AB7" },
  low:      { symbol: "─", color: "#1D9E75" },
  // Indicator strip aliases
  bad:      { symbol: "●", color: "#E24B4A" },
  warn:     { symbol: "▲", color: "#BA7517" },
  good:     { symbol: "✓", color: "#1D9E75" },
};

interface SeverityBadgeProps {
  severity: string;
  label?: string;
}

function SeverityBadge({ severity, label }: SeverityBadgeProps) {
  const key = severity.toLowerCase();
  const cfg = SEVERITY_CONFIG[key] ?? { symbol: "◆", color: "#534AB7" };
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
        borderColor: `${cfg.color}44`,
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
