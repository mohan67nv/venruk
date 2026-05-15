"use client";

import React, { memo } from "react";

import type { BatchAWidgetProps, RecommendationListDTO } from "@/lib/dtos/batch-a";
import WidgetFrame from "@/vds/primitives/WidgetFrame";

import { PanelList, displayEnum, displayTitle } from "./shared";

function RecommendationListWidget({ dto }: BatchAWidgetProps<RecommendationListDTO>) {
  return (
    <WidgetFrame title="Recommendations" subtitle={`${dto.count} total`}>
      <PanelList
        items={dto.items}
        emptyTitle="No recommendations"
        scroll
        renderItem={(item) => (
          <>
            <div className="text-sm font-semibold vds-clamp-title">{displayTitle(item.title)}</div>
            <div className="text-xs text-muted">Priority {displayEnum(item.priority)}</div>
          </>
        )}
      />
    </WidgetFrame>
  );
}

export default memo(RecommendationListWidget);
