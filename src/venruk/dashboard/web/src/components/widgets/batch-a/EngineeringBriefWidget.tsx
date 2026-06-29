"use client";

import React, { memo } from "react";

import type { BatchAWidgetProps, EngineeringBriefDTO } from "@/lib/dtos/batch-a";
import WidgetFrame from "@/vds/primitives/WidgetFrame";

function EngineeringBriefWidget({ dto }: BatchAWidgetProps<EngineeringBriefDTO>) {
  return (
    <WidgetFrame title="Engineering Brief">
      <p className="text-lg font-semibold" style={{ marginBottom: "0.75rem" }}>
        {dto.headline}
      </p>
      {dto.body.map((line, index) => (
        <p key={index} className="text-sm text-muted" style={{ margin: "0.35rem 0" }}>
          {line}
        </p>
      ))}
    </WidgetFrame>
  );
}

export default memo(EngineeringBriefWidget);
