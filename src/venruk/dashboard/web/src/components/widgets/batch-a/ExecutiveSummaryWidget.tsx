"use client";

import React, { memo } from "react";

import type { BatchAWidgetProps, ExecutiveSummaryDTO } from "@/lib/dtos/batch-a";
import WidgetFrame from "@/vds/primitives/WidgetFrame";

function ExecutiveSummaryWidget({ dto }: BatchAWidgetProps<ExecutiveSummaryDTO>) {
  return (
    <WidgetFrame title="Executive Summary">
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

export default memo(ExecutiveSummaryWidget);
