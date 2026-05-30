"use client";

import React, { memo, useMemo, useState } from "react";

import type { BatchAWidgetProps, RecommendationListDTO } from "@/lib/dtos/batch-a";
import WidgetFrame from "@/vds/primitives/WidgetFrame";

import { PanelList, displayEnum, displayTitle } from "./shared";

const PAGE_SIZE = 5;

function RecommendationListWidget({ dto }: BatchAWidgetProps<RecommendationListDTO>) {
  const [page, setPage] = useState(0);
  const items = dto.items ?? [];
  const totalCount = dto.count ?? items.length;
  const pageCount = Math.ceil(totalCount / PAGE_SIZE);
  const visibleStart = page * PAGE_SIZE;
  const visibleItems = useMemo(
    () => items.slice(visibleStart, visibleStart + PAGE_SIZE),
    [items, visibleStart],
  );

  const subtitle =
    totalCount <= PAGE_SIZE
      ? `${totalCount} total`
      : `${Math.min(PAGE_SIZE, totalCount - visibleStart)} of ${totalCount} recommendations`;

  return (
    <WidgetFrame title="Recommendations" subtitle={subtitle} className="recommendation-list-widget">
      <PanelList
        items={visibleItems}
        emptyTitle="No recommendations"
        renderItem={(item) => (
          <>
            <div className="text-sm font-semibold vds-clamp-title">{displayTitle(item.title)}</div>
            <div className="text-xs text-muted">Priority {displayEnum(item.priority)}</div>
          </>
        )}
      />
      {pageCount > 1 ? (
        <div
          style={{
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            gap: "0.75rem",
            paddingTop: "0.5rem",
            marginTop: "auto",
          }}
        >
          <button
            type="button"
            disabled={page === 0}
            onClick={() => setPage((current) => Math.max(0, current - 1))}
            style={{
              padding: "0.25rem 0.55rem",
              fontSize: "0.72rem",
              borderRadius: "6px",
              border: "1px solid var(--border-default)",
              background: "transparent",
              color: page === 0 ? "var(--text-muted)" : "var(--text-default)",
              cursor: page === 0 ? "not-allowed" : "pointer",
            }}
          >
            ← Prev
          </button>
          <span style={{ fontSize: "0.72rem", color: "var(--text-muted)" }}>
            Page {page + 1} of {pageCount}
          </span>
          <button
            type="button"
            disabled={page >= pageCount - 1}
            onClick={() => setPage((current) => Math.min(pageCount - 1, current + 1))}
            style={{
              padding: "0.25rem 0.55rem",
              fontSize: "0.72rem",
              borderRadius: "6px",
              border: "1px solid var(--border-default)",
              background: "transparent",
              color: page >= pageCount - 1 ? "var(--text-muted)" : "var(--text-default)",
              cursor: page >= pageCount - 1 ? "not-allowed" : "pointer",
            }}
          >
            Next →
          </button>
        </div>
      ) : null}
    </WidgetFrame>
  );
}

export default memo(RecommendationListWidget);
