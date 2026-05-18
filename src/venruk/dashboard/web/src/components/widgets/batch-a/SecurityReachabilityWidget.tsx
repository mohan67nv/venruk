"use client";

import React, { memo } from "react";

import type { BatchAWidgetProps, ReachabilityDTO } from "@/lib/dtos/batch-a";
import WidgetFrame from "@/vds/primitives/WidgetFrame";

function gradeLabel(grade?: string): string {
  if (!grade) {
    return "Unknown";
  }
  return grade.charAt(0).toUpperCase() + grade.slice(1);
}

function SecurityReachabilityWidget({ dto }: BatchAWidgetProps<ReachabilityDTO>) {
  return (
    <WidgetFrame title="Reachability" subtitle={`Grade: ${gradeLabel(dto.grade)}`}>
      <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: "0.75rem" }}>
        <div>
          <div className="text-xs text-muted">Reachable</div>
          <div className="text-xl font-bold">{dto.reachable_findings}</div>
        </div>
        <div>
          <div className="text-xs text-muted">Total</div>
          <div className="text-xl font-bold">{dto.total_findings}</div>
        </div>
        <div>
          <div className="text-xs text-muted">Coverage</div>
          <div className="text-xl font-bold">{dto.coverage_pct}%</div>
        </div>
      </div>
      {dto.grade ? (
        <div
          className="text-xs font-semibold"
          style={{
            marginTop: "0.75rem",
            display: "inline-block",
            padding: "0.2rem 0.5rem",
            borderRadius: "0.25rem",
            background: "var(--vds-surface-muted, rgba(255,255,255,0.06))",
          }}
        >
          Reachability grade: {gradeLabel(dto.grade)}
        </div>
      ) : null}
    </WidgetFrame>
  );
}

export default memo(SecurityReachabilityWidget);
