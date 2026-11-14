"use client";

import React, { memo } from "react";

import type { BatchAWidgetProps, RiskDeltaDTO } from "@/lib/dtos/batch-a";
import SeverityBadge from "@/vds/components/SeverityBadge";
import WidgetFrame from "@/vds/primitives/WidgetFrame";

function ProgressBar({ value, max, tone }: { value: number; max: number; tone: string }) {
  const width = max > 0 ? `${Math.min(100, Math.round((value / max) * 100))}%` : "0%";
  return (
    <div className="risk-delta-bar-track">
      <div className="risk-delta-bar-fill" style={{ width, background: tone }} />
    </div>
  );
}

function RiskDeltaWidget({ dto }: BatchAWidgetProps<RiskDeltaDTO>) {
  const maxValue = Math.max(dto.introduced, dto.fixed, dto.regressed, 1);
  return (
    <WidgetFrame title="Risk Delta" subtitle={`Since ${dto.since}`}>
      <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: "0.75rem" }}>
        <div>
          <div className="text-xs text-muted">Introduced</div>
          <div className="text-xl font-bold">+{dto.introduced}</div>
          <ProgressBar value={dto.introduced} max={maxValue} tone="var(--color-chart-critical)" />
          <div className="text-xs text-muted" style={{ marginTop: "0.25rem" }}>
            ● critical
          </div>
        </div>
        <div>
          <div className="text-xs text-muted">Fixed</div>
          <div className="text-xl font-bold">−{dto.fixed}</div>
          <ProgressBar value={dto.fixed} max={maxValue} tone="var(--color-chart-positive)" />
          <div className="text-xs text-muted" style={{ marginTop: "0.25rem" }}>
            ✓ resolved
          </div>
        </div>
        <div>
          <div className="text-xs text-muted">Regressed</div>
          <div className="text-xl font-bold">↑{dto.regressed}</div>
          <ProgressBar value={dto.regressed} max={maxValue} tone="var(--color-chart-warn)" />
          <div className="text-xs text-muted" style={{ marginTop: "0.25rem" }}>
            ↑ urgent
          </div>
        </div>
      </div>
      <div style={{ marginTop: "0.75rem", display: "flex", alignItems: "center", gap: "0.5rem" }}>
        <SeverityBadge severity={dto.classification} label={dto.classification} />
        <span className="text-xs text-muted">Score {dto.risk_score}</span>
      </div>
    </WidgetFrame>
  );
}

export default memo(RiskDeltaWidget);
