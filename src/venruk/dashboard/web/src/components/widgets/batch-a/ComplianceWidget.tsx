"use client";

import React, { memo } from "react";

import type { BatchAWidgetProps, ComplianceDTO } from "@/lib/dtos/batch-a";
import WidgetFrame from "@/vds/primitives/WidgetFrame";

function ComplianceWidget({ dto }: BatchAWidgetProps<ComplianceDTO>) {
  return (
    <WidgetFrame title="Compliance">
      <div style={{ display: "grid", gap: "0.5rem" }}>
        <div style={{ display: "flex", justifyContent: "space-between" }}>
          <span className="text-sm text-muted">Policy evaluations</span>
          <span className="font-semibold">{dto.policy_results}</span>
        </div>
        <div style={{ display: "flex", justifyContent: "space-between" }}>
          <span className="text-sm text-muted">Blocked policies</span>
          <span className="font-semibold">{dto.blocked_policies}</span>
        </div>
        <div style={{ display: "flex", justifyContent: "space-between" }}>
          <span className="text-sm text-muted">Approval required</span>
          <span className="font-semibold">{dto.approval_required}</span>
        </div>
      </div>
    </WidgetFrame>
  );
}

export default memo(ComplianceWidget);
