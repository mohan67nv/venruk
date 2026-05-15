"use client";

import React, { memo } from "react";

import type { BatchAWidgetProps, AttackSurfaceDTO } from "@/lib/dtos/batch-a";
import SeverityBadge from "@/vds/components/SeverityBadge";
import WidgetFrame from "@/vds/primitives/WidgetFrame";

function AttackSurfaceWidget({ dto }: BatchAWidgetProps<AttackSurfaceDTO>) {
  return (
    <WidgetFrame title="Attack Surface">
      <div className="text-2xl font-bold">{dto.security_findings}</div>
      <div className="text-sm text-muted" style={{ marginTop: "0.35rem" }}>
        Security findings of {dto.total_findings} total
      </div>
      <div style={{ marginTop: "0.5rem" }}>
        <SeverityBadge severity={dto.risk_classification} label={dto.risk_classification} />
      </div>
    </WidgetFrame>
  );
}

export default memo(AttackSurfaceWidget);
