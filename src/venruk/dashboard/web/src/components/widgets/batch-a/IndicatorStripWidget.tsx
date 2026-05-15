"use client";

import React, { memo } from "react";

import type { BatchAWidgetProps, IndicatorStripDTO } from "@/lib/dtos/batch-a";
import SeverityBadge from "@/vds/components/SeverityBadge";
import WidgetFrame from "@/vds/primitives/WidgetFrame";

function IndicatorStripWidget({ dto }: BatchAWidgetProps<IndicatorStripDTO>) {
  return (
    <WidgetFrame title="Indicator Strip">
      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(160px, 1fr))",
          gap: "0.75rem",
        }}
      >
        {dto.indicators.map((indicator) => (
          <div key={indicator.name} className="glass-panel" style={{ padding: "0.75rem" }} title={indicator.explanation}>
            <div className="text-xs text-muted">{indicator.name}</div>
            <div style={{ display: "flex", alignItems: "center", gap: "0.5rem", marginTop: "0.25rem" }}>
              <span className="text-lg font-bold">{indicator.value}</span>
              <span className="text-sm">{indicator.trend}</span>
            </div>
            <div style={{ marginTop: "0.35rem" }}>
              <SeverityBadge severity={indicator.severity} />
            </div>
          </div>
        ))}
      </div>
    </WidgetFrame>
  );
}

export default memo(IndicatorStripWidget);
