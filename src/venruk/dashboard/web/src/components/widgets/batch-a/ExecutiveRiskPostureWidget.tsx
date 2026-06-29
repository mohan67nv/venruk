"use client";

import React, { memo } from "react";

import type { BatchAWidgetProps, ExecutiveRiskPostureDTO } from "@/lib/dtos/batch-a";
import WidgetFrame from "@/vds/primitives/WidgetFrame";

function ExecutiveRiskPostureWidget({ dto }: BatchAWidgetProps<ExecutiveRiskPostureDTO>) {
  return (
    <WidgetFrame title="Risk Posture">
      <div style={{ display: "grid", gap: "0.5rem" }}>
        <div className="text-sm">
          Classification: <span className="font-semibold">{dto.classification}</span>
        </div>
        <div className="text-sm text-muted">
          {dto.reachable_issues} priority issues of {dto.total_issues} total require attention
        </div>
        <div className="text-xs text-muted">Trend: {dto.trend}</div>
      </div>
    </WidgetFrame>
  );
}

export default memo(ExecutiveRiskPostureWidget);
