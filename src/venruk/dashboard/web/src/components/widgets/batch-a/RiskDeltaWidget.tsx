"use client";

import React, { memo } from "react";

import type { BatchAWidgetProps, RiskDeltaDTO } from "@/lib/dtos/batch-a";
import SeverityBadge from "@/vds/components/SeverityBadge";
import WidgetFrame from "@/vds/primitives/WidgetFrame";

function RiskDeltaWidget({ dto }: BatchAWidgetProps<RiskDeltaDTO>) {
  return (
    <WidgetFrame title="Risk Delta" subtitle={`Since ${dto.since}`}>
      <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: "0.75rem" }}>
        <div>
          <div className="text-xs text-muted">Introduced</div>
          <div className="text-xl font-bold">+{dto.introduced}</div>
        </div>
        <div>
          <div className="text-xs text-muted">Fixed</div>
          <div className="text-xl font-bold">−{dto.fixed}</div>
        </div>
        <div>
          <div className="text-xs text-muted">Regressed</div>
          <div className="text-xl font-bold">↑{dto.regressed}</div>
        </div>
      </div>
      <div style={{ marginTop: "0.75rem" }}>
        <SeverityBadge severity={dto.classification} label={dto.classification} />
        <span className="text-xs text-muted" style={{ marginLeft: "0.5rem" }}>
          Score {dto.risk_score}
        </span>
      </div>
    </WidgetFrame>
  );
}

export default memo(RiskDeltaWidget);
