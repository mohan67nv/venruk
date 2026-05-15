"use client";

import React, { memo } from "react";

import type { BatchAWidgetProps, ReachabilityDTO } from "@/lib/dtos/batch-a";
import WidgetFrame from "@/vds/primitives/WidgetFrame";

function SecurityReachabilityWidget({ dto }: BatchAWidgetProps<ReachabilityDTO>) {
  return (
    <WidgetFrame title="Reachability">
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
    </WidgetFrame>
  );
}

export default memo(SecurityReachabilityWidget);
