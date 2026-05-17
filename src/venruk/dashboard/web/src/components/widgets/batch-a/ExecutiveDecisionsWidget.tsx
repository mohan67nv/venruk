"use client";

import React, { memo } from "react";

import type { BatchAWidgetProps, ExecutiveDecisionsDTO } from "@/lib/dtos/batch-a";
import SeverityBadge from "@/vds/components/SeverityBadge";
import WidgetFrame from "@/vds/primitives/WidgetFrame";

import { PanelList, displayEnum, displayTitle } from "./shared";

function ExecutiveDecisionsWidget({ dto }: BatchAWidgetProps<ExecutiveDecisionsDTO>) {
  return (
    <WidgetFrame title="Priority Decisions" subtitle={`Top ${dto.count}`}>
      <PanelList
        items={dto.items}
        emptyTitle="No priority decisions"
        renderItem={(item) => (
          <>
            <div className="text-sm font-semibold vds-clamp-title">{displayTitle(item.title)}</div>
            <div style={{ display: "flex", gap: "0.5rem", marginTop: "0.5rem", flexWrap: "wrap" }}>
              <SeverityBadge severity={displayEnum(item.severity, "medium")} />
              <span className="text-xs text-muted">Priority {displayEnum(item.priority)}</span>
            </div>
          </>
        )}
      />
    </WidgetFrame>
  );
}

export default memo(ExecutiveDecisionsWidget);
