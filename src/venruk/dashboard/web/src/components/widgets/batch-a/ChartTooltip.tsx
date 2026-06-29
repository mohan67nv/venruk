"use client";

import React from "react";

import type { TooltipProps } from "recharts";

export function formatChartLabel(label: unknown): string {
  const text = String(label ?? "").trim();
  if (!text) {
    return "";
  }
  const parsed = Date.parse(text);
  if (!Number.isNaN(parsed)) {
    return new Date(parsed).toLocaleDateString(undefined, {
      month: "short",
      day: "numeric",
      year: "numeric",
    });
  }
  return text;
}

export default function ChartTooltip({
  active,
  payload,
  label,
}: TooltipProps<number, string>) {
  if (!active || !payload?.length) {
    return null;
  }

  const formattedLabel = formatChartLabel(label);

  return (
    <div className="vds-chart-tooltip">
      {formattedLabel ? <div className="vds-chart-tooltip-label">{formattedLabel}</div> : null}
      {payload.map((entry) => (
        <div key={String(entry.dataKey ?? entry.name)} className="vds-chart-tooltip-row">
          <span>{entry.name ?? entry.dataKey ?? "Value"}</span>
          <strong>{entry.value}</strong>
        </div>
      ))}
    </div>
  );
}
