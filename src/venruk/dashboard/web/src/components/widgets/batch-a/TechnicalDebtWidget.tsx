"use client";

import React, { memo } from "react";

import type { BatchAWidgetProps, TechnicalDebtDTO } from "@/lib/dtos/batch-a";
import SeverityBadge from "@/vds/components/SeverityBadge";
import WidgetFrame from "@/vds/primitives/WidgetFrame";

function TechnicalDebtWidget({ dto }: BatchAWidgetProps<TechnicalDebtDTO>) {
  const entries = Object.entries(dto.by_severity ?? {});
  return (
    <WidgetFrame title="Technical Debt" subtitle={`${dto.finding_count} findings`}>
      <div style={{ display: "grid", gap: "0.5rem" }}>
        {entries.map(([severity, count]) => (
          <div key={severity} style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
            <SeverityBadge severity={severity} label={severity} />
            <span className="font-semibold">{count}</span>
          </div>
        ))}
      </div>
    </WidgetFrame>
  );
}

export default memo(TechnicalDebtWidget);
