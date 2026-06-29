"use client";

import React from "react";

interface KpiWidgetProps {
  label: string;
  value: string | number;
  hint?: string;
}

export default function KpiWidget({ label, value, hint }: KpiWidgetProps) {
  return (
    <div className="glass-panel" style={{ padding: "1.25rem" }}>
      <div className="text-sm text-muted" style={{ marginBottom: "0.35rem" }}>
        {label}
      </div>
      <div className="text-2xl font-bold">{value}</div>
      {hint ? (
        <div className="text-xs text-muted" style={{ marginTop: "0.35rem" }}>
          {hint}
        </div>
      ) : null}
    </div>
  );
}
