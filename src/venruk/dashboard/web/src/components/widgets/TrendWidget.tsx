"use client";

import React from "react";

interface TrendWidgetProps {
  label: string;
  points: Array<{ at: string; value: string | number }>;
}

export default function TrendWidget({ label, points }: TrendWidgetProps) {
  const latest = points.length ? points[points.length - 1].value : "—";
  return (
    <div className="glass-panel" style={{ padding: "1.25rem" }}>
      <div className="text-sm text-muted">{label}</div>
      <div className="text-xl font-bold" style={{ marginTop: "0.35rem" }}>
        {latest}
      </div>
      <div className="text-xs text-muted" style={{ marginTop: "0.5rem" }}>
        {points.length} snapshot{points.length === 1 ? "" : "s"} tracked
      </div>
    </div>
  );
}
