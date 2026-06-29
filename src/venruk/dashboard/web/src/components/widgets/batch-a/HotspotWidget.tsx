"use client";

import React, { memo } from "react";

import type { BatchAWidgetProps, HotspotDTO } from "@/lib/dtos/batch-a";
import WidgetFrame from "@/vds/primitives/WidgetFrame";

import { PanelList, displayTitle } from "./shared";

function HotspotWidget({ dto }: BatchAWidgetProps<HotspotDTO>) {
  return (
    <WidgetFrame title="Hotspots" subtitle={`${dto.finding_count} findings`}>
      <PanelList
        items={dto.items}
        emptyTitle="No hotspot files"
        renderItem={(item) => (
          <div style={{ display: "flex", justifyContent: "space-between", gap: "1rem", minWidth: 0 }}>
            <span className="text-sm vds-truncate-path" title={String(item.path)}>
              {displayTitle(item.path, 120)}
            </span>
            <span className="text-sm font-semibold">{String(item.finding_count)}</span>
          </div>
        )}
      />
    </WidgetFrame>
  );
}

export default memo(HotspotWidget);
