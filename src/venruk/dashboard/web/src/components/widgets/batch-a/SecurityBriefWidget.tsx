"use client";

import React, { memo } from "react";

import type { BatchAWidgetProps, SecurityBriefDTO } from "@/lib/dtos/batch-a";
import WidgetFrame from "@/vds/primitives/WidgetFrame";

function SecurityBriefWidget({ dto }: BatchAWidgetProps<SecurityBriefDTO>) {
  return (
    <WidgetFrame title="Security Brief">
      <p className="text-lg font-semibold">{dto.headline}</p>
      {dto.body.map((line, index) => (
        <p key={index} className="text-sm text-muted" style={{ marginTop: "0.35rem" }}>
          {line}
        </p>
      ))}
    </WidgetFrame>
  );
}

export default memo(SecurityBriefWidget);
