"use client";

import React, { memo } from "react";

const SEVERITY_SYMBOL: Record<string, string> = {
  critical: "●",
  bad: "●",
  warn: "▲",
  good: "✓",
  medium: "▲",
};

interface SeverityBadgeProps {
  severity: string;
  label?: string;
}

function SeverityBadge({ severity, label }: SeverityBadgeProps) {
  const key = severity.toLowerCase();
  const symbol = SEVERITY_SYMBOL[key] ?? "•";
  return (
    <span
      className={`severity-badge severity-${key}`}
      title={label ?? severity}
      aria-label={`${label ?? severity} severity`}
    >
      <span aria-hidden="true">{symbol}</span> {label ?? severity}
    </span>
  );
}

export default memo(SeverityBadge);
