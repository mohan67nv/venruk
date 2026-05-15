"use client";

import React, { memo } from "react";

import type { BatchAWidgetProps, ArchitectureHealthDTO } from "@/lib/dtos/batch-a";
import WidgetFrame from "@/vds/primitives/WidgetFrame";

function ArchitectureHealthWidget({ dto }: BatchAWidgetProps<ArchitectureHealthDTO>) {
  return (
    <WidgetFrame title="Architecture Health">
      <div className="text-2xl font-bold">{dto.grade}</div>
      <div className="text-sm text-muted" style={{ marginTop: "0.35rem" }}>
        Score {dto.score} · Review {dto.review_status}
      </div>
    </WidgetFrame>
  );
}

export default memo(ArchitectureHealthWidget);
