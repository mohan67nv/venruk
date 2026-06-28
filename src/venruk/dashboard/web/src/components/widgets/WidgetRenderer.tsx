"use client";

import React from "react";
import type { WidgetDTO } from "@/lib/types";
import KpiWidget from "@/components/widgets/KpiWidget";
import SummaryWidget from "@/components/widgets/SummaryWidget";
import TrendWidget from "@/components/widgets/TrendWidget";

interface WidgetRendererProps {
  widget: WidgetDTO;
}

export default function WidgetRenderer({ widget }: WidgetRendererProps) {
  const type = String(widget.type ?? "summary");
  const id = String(widget.id ?? type);

  if (type === "kpi" || id.includes("score") || id.includes("kpi")) {
    return (
      <KpiWidget
        label={id.replace(/_/g, " ")}
        value={String(widget.score ?? widget.status ?? widget.value ?? "—")}
        hint={widget.grade ? `Grade ${widget.grade}` : undefined}
      />
    );
  }

  if (type === "trend") {
    const points = Array.isArray(widget.points)
      ? (widget.points as Array<{ at: string; value: string | number }>)
      : [];
    return <TrendWidget label={id.replace(/_/g, " ")} points={points} />;
  }

  if (type === "risk") {
    return (
      <SummaryWidget
        title="Risk"
        body={String(widget.classification ?? widget.status ?? "Unknown")}
      />
    );
  }

  if (type === "chart") {
    return (
      <div className="glass-panel" style={{ padding: "1.25rem", minHeight: "120px" }}>
        <div className="text-sm text-muted">Chart placeholder — {id}</div>
      </div>
    );
  }

  return (
    <SummaryWidget
      title={id.replace(/_/g, " ")}
      body={<pre style={{ whiteSpace: "pre-wrap" }}>{JSON.stringify(widget, null, 2)}</pre>}
    />
  );
}
