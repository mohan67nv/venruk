"use client";

import React, { memo } from "react";

import type { BatchAWidgetProps, SecretDetectionDTO } from "@/lib/dtos/batch-a";
import WidgetFrame from "@/vds/primitives/WidgetFrame";

function SecretDetectionWidget({ dto }: BatchAWidgetProps<SecretDetectionDTO>) {
  return (
    <WidgetFrame title="Secret Detection">
      <div className="text-2xl font-bold">{dto.count}</div>
      <div className="text-sm text-muted" style={{ marginTop: "0.35rem" }}>
        {dto.blocked} blocked by policy
      </div>
    </WidgetFrame>
  );
}

export default memo(SecretDetectionWidget);
