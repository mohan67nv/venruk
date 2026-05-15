"use client";

import React, { memo } from "react";

import type { BatchAWidgetProps, DependencyRiskDTO } from "@/lib/dtos/batch-a";
import SeverityBadge from "@/vds/components/SeverityBadge";
import WidgetFrame from "@/vds/primitives/WidgetFrame";

function DependencyRiskWidget({ dto }: BatchAWidgetProps<DependencyRiskDTO>) {
  return (
    <WidgetFrame title="Dependency Risk">
      <div className="text-2xl font-bold">{dto.count}</div>
      <div style={{ marginTop: "0.5rem" }}>
        <SeverityBadge severity={dto.severity} />
      </div>
    </WidgetFrame>
  );
}

export default memo(DependencyRiskWidget);
