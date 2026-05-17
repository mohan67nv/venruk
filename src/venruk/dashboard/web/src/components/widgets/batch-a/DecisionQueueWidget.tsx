"use client";

import React, { memo } from "react";

import type { BatchAWidgetProps, DecisionQueueDTO } from "@/lib/dtos/batch-a";
import SeverityBadge from "@/vds/components/SeverityBadge";
import WidgetFrame from "@/vds/primitives/WidgetFrame";

import { PanelList, displayEnum, displayTitle } from "./shared";

function DecisionQueueWidget({ dto, profile }: BatchAWidgetProps<DecisionQueueDTO>) {
  return (
    <WidgetFrame title="Decision Queue" subtitle={`Top ${dto.count}`}>
      <PanelList
        items={dto.items}
        emptyTitle="No decisions queued"
        scroll
        renderItem={(item) => (
          <>
            <div className="text-sm font-semibold vds-clamp-title">{displayTitle(item.title)}</div>
            {profile !== "executive" && item.rationale ? (
              <div className="text-xs text-muted vds-clamp-title" style={{ marginTop: "0.35rem" }}>
                {displayTitle(item.rationale, 280)}
              </div>
            ) : null}
            <div style={{ display: "flex", gap: "0.5rem", marginTop: "0.5rem", flexWrap: "wrap" }}>
              <SeverityBadge severity={displayEnum(item.severity, "medium")} />
              <span className="text-xs text-muted">Effort {displayEnum(item.effort_band)}</span>
            </div>
            {profile === "developer" && item.command ? (
              <code className="text-xs" style={{ display: "block", marginTop: "0.5rem", opacity: 0.9 }}>
                {String(item.command)}
              </code>
            ) : null}
          </>
        )}
      />
    </WidgetFrame>
  );
}

export default memo(DecisionQueueWidget);
