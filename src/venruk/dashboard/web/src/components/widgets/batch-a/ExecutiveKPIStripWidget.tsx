"use client";

import React, { memo } from "react";

import type { BatchAWidgetProps, ExecutiveKPIStripDTO } from "@/lib/dtos/batch-a";
import WidgetFrame from "@/vds/primitives/WidgetFrame";

function ExecutiveKPIStripWidget({ dto }: BatchAWidgetProps<ExecutiveKPIStripDTO>) {
  return (
    <WidgetFrame title="Key Indicators">
      <div style={{ display: "grid", gridTemplateColumns: "repeat(2, 1fr)", gap: "0.75rem" }}>
        <div>
          <div className="text-xs text-muted">Health grade</div>
          <div className="text-2xl font-bold">{dto.grade}</div>
        </div>
        <div>
          <div className="text-xs text-muted">Overall score</div>
          <div className="text-2xl font-bold">{Math.round(dto.score)}</div>
        </div>
        <div>
          <div className="text-xs text-muted">Status</div>
          <div className="text-sm font-semibold">{String(dto.health_status).replace(/_/g, " ")}</div>
        </div>
        <div>
          <div className="text-xs text-muted">Blocked / approval</div>
          <div className="text-sm font-semibold">
            {dto.blocked_items} blocked · {dto.approval_required} pending
          </div>
        </div>
      </div>
    </WidgetFrame>
  );
}

export default memo(ExecutiveKPIStripWidget);
