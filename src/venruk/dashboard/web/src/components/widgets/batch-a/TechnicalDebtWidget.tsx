"use client";

import React, { memo, useState } from "react";

import type { BatchAWidgetProps, TechnicalDebtCategory, TechnicalDebtDTO } from "@/lib/dtos/batch-a";
import SeverityBadge from "@/vds/components/SeverityBadge";
import WidgetFrame from "@/vds/primitives/WidgetFrame";

const SEVERITY_ORDER = ["critical", "high", "medium", "low"] as const;

function normalizeDebtCounts(bySeverity: Record<string, number>): Record<string, number> {
  const out: Record<string, number> = {};
  for (const [key, count] of Object.entries(bySeverity ?? {})) {
    const normalized = key.toLowerCase() === "remaining" ? "medium" : key.toLowerCase();
    out[normalized] = (out[normalized] ?? 0) + count;
  }
  return out;
}

function CategoryRow({ category }: { category: TechnicalDebtCategory }) {
  const [expanded, setExpanded] = useState(false);
  const fixable = category.auto_fixable;
  return (
    <div className="debt-category-row">
      <div style={{ display: "flex", justifyContent: "space-between", gap: "0.75rem", alignItems: "center" }}>
        <button type="button" className="debt-category-toggle" onClick={() => setExpanded((open) => !open)}>
          <span className="font-semibold">{category.name}</span>
          <span className="text-muted" style={{ marginLeft: "0.5rem" }}>
            {category.count}
          </span>
        </button>
        <div style={{ display: "flex", gap: "0.45rem", alignItems: "center", flexWrap: "wrap" }}>
          {fixable > 0 ? (
            <span className="engineering-brief-chip" style={{ color: "var(--color-status-good)" }}>
              ● {fixable} auto-fixable
            </span>
          ) : null}
          {category.manual > 0 ? (
            <span className="engineering-brief-chip">● {category.manual} manual</span>
          ) : null}
          {category.blocked > 0 ? (
            <span className="engineering-brief-chip" style={{ color: "var(--color-status-warn)" }} title="Dependency or human decision required">
              ● {category.blocked} blocked
            </span>
          ) : null}
          {fixable > 0 ? (
            <button type="button" className="decision-action-btn" style={{ color: "var(--primary-default)" }}>
              Fix {fixable} ▶
            </button>
          ) : null}
        </div>
      </div>
      {expanded ? (
        <p className="text-xs text-muted" style={{ marginTop: "0.45rem" }}>
          Auto-fixable items link to the Decision Queue. Blocked items need a human decision or dependency upgrade.
        </p>
      ) : null}
    </div>
  );
}

function TechnicalDebtWidget({ dto }: BatchAWidgetProps<TechnicalDebtDTO>) {
  const categories = dto.categories ?? [];
  const normalized = normalizeDebtCounts(dto.by_severity ?? {});
  const severityEntries = SEVERITY_ORDER.filter((severity) => (normalized[severity] ?? 0) > 0).map(
    (severity) => [severity, normalized[severity]] as const,
  );

  return (
    <WidgetFrame title="Technical Debt" subtitle={`${dto.finding_count} findings`}>
      {categories.length > 0 ? (
        <div style={{ display: "grid", gap: "0.65rem" }}>
          {categories.map((category) => (
            <CategoryRow key={category.name} category={category} />
          ))}
        </div>
      ) : (
        <div style={{ display: "grid", gap: "0.5rem" }}>
          {severityEntries.map(([severity, count]) => (
            <div key={severity} style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
              <SeverityBadge severity={severity} label={severity} />
              <span className="font-semibold">{count}</span>
            </div>
          ))}
        </div>
      )}
    </WidgetFrame>
  );
}

export default memo(TechnicalDebtWidget);
