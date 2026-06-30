"use client";

import React, { memo, useMemo, useState } from "react";

import type { BatchAWidgetProps, RankedDecisionItem, RecommendationListDTO } from "@/lib/dtos/batch-a";
import WidgetFrame from "@/vds/primitives/WidgetFrame";

import { PanelList, RECOMMENDATION_GROUP_LABELS, displayEnum, displayTitle } from "./shared";

const PAGE_SIZE = 5;
const GROUP_ORDER = ["quick_wins", "high_impact", "architecture", "security", "delivery"] as const;

function FixCommandPanel({ command }: { command: string }) {
  const [copied, setCopied] = useState(false);
  const copy = () => {
    void navigator.clipboard?.writeText(command);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };
  return (
    <div className="engineering-brief-command-row" style={{ marginTop: "0.45rem" }}>
      <code className="engineering-brief-command">{command}</code>
      <button type="button" className="engineering-brief-copy" onClick={copy}>
        {copied ? "Copied" : "Copy"}
      </button>
    </div>
  );
}

function RecommendationRow({
  row,
  scanId,
}: {
  row: RankedDecisionItem;
  scanId?: string;
}) {
  const [showFix, setShowFix] = useState(false);
  const command =
    row.command ||
    (row.finding_id ? `venruk fix${scanId ? ` --scan ${scanId}` : ""} --finding ${row.finding_id}` : "");

  return (
    <>
      <div className="text-sm font-semibold vds-clamp-title">
        [{row.rank ?? "—"}] {displayTitle(row.title)}
      </div>
      <div className="text-xs text-muted">
        Expected savings: {row.expected_savings_hours ?? "—"} engineering hours · Confidence{" "}
        {row.confidence ? `${Math.round(row.confidence * 100)}%` : "—"} · Effort{" "}
        {displayEnum(row.effort_band)}
      </div>
      <div className="decision-action-row" style={{ marginTop: "0.45rem" }}>
        <button
          type="button"
          className="decision-action-btn"
          style={{ color: "var(--primary-default)", fontWeight: 600 }}
          onClick={() => setShowFix((open) => !open)}
        >
          Fix now {showFix ? "▾" : "▶"}
        </button>
        <button type="button" className="decision-action-btn">
          View evidence
        </button>
      </div>
      {showFix && command ? <FixCommandPanel command={command} /> : null}
      {showFix && !command ? (
        <p className="text-xs text-muted" style={{ marginTop: "0.45rem" }}>
          No fix command available for this recommendation yet.
        </p>
      ) : null}
    </>
  );
}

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

  const grouped = useMemo(() => {
    const buckets = new Map<string, RankedDecisionItem[]>();
    for (const item of visibleItems) {
      const key = item.group ?? "high_impact";
      const list = buckets.get(key) ?? []; // venruk:ignore CC-JS-005
      list.push(item);
      buckets.set(key, list);
    }
    return GROUP_ORDER.filter((key) => buckets.has(key)).map((key) => ({
      key,
      label: RECOMMENDATION_GROUP_LABELS[key] ?? key,
      items: buckets.get(key) ?? [], // venruk:ignore CC-JS-005
    }));
  }, [visibleItems]);

  const subtitle =
    totalCount <= PAGE_SIZE
      ? `${totalCount} ranked by ROI`
      : `${Math.min(PAGE_SIZE, totalCount - visibleStart)} of ${totalCount} recommendations`;

  return (
    <WidgetFrame title="Recommendations" subtitle={subtitle} className="recommendation-list-widget">
      <div style={{ display: "grid", gap: "0.85rem" }}>
        {grouped.map((group) => (
          <section key={group.key}>
            <div className="recommendation-group-label">{group.label}</div>
            <PanelList
              items={group.items}
              emptyTitle="No recommendations"
              renderItem={(item) => (
                <RecommendationRow row={item as unknown as RankedDecisionItem} scanId={dto.scan_id} />
              )}
            />
          </section>
        ))}
      </div>
      {pageCount > 1 ? (
        <div className="recommendation-pagination">
          <button type="button" disabled={page === 0} onClick={() => setPage((current) => Math.max(0, current - 1))}>
            ← Prev
          </button>
          <span>
            Page {page + 1} of {pageCount}
          </span>
          <button
            type="button"
            disabled={page >= pageCount - 1}
            onClick={() => setPage((current) => Math.min(pageCount - 1, current + 1))}
          >
            Next →
          </button>
        </div>
      ) : null}
    </WidgetFrame>
  );
}

export default memo(RecommendationListWidget);
