"use client";

import React, { memo } from "react";

import type { BatchAWidgetProps, IndicatorStripDTO } from "@/lib/dtos/batch-a";
import SeverityBadge from "@/vds/components/SeverityBadge";
import WidgetFrame from "@/vds/primitives/WidgetFrame";

function IndicatorStripWidget({ dto }: BatchAWidgetProps<IndicatorStripDTO>) {
  return (
    <WidgetFrame title="Indicator Strip">
      <div className="indicator-strip-grid">
        {dto.indicators.map((indicator) => (
          <button
            key={indicator.name}
            type="button"
            className="indicator-card vds-interactive-card"
            title={indicator.explanation}
          >
            <div className="widget-label">{indicator.name}</div>
            <div style={{ display: "flex", alignItems: "center", gap: "0.5rem", marginTop: "0.25rem" }}>
              <span className="indicator-card-value text-lg font-bold">{indicator.value}</span>
              <span className="text-sm" style={{ color: "var(--text-muted)" }}>
                {indicator.trend}
              </span>
            </div>
            {indicator.delta_label ? (
              <div className="text-xs text-muted" style={{ marginTop: "0.25rem" }}>
                {indicator.delta_label}
              </div>
            ) : null}
            <div style={{ marginTop: "0.35rem" }}>
              <SeverityBadge severity={indicator.severity} />
            </div>
          </button>
        ))}
      </div>
    </WidgetFrame>
  );
}

export default memo(IndicatorStripWidget);
