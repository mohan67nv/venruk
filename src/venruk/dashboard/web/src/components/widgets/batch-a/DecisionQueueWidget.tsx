"use client";

import React, { memo, useMemo } from "react";

import type { BatchAWidgetProps, ComparativeDecision, DecisionItem, DecisionQueueDTO } from "@/lib/dtos/batch-a";
import SeverityBadge from "@/vds/components/SeverityBadge";
import WidgetFrame from "@/vds/primitives/WidgetFrame";

import { PanelList, displayEnum, displayTitle } from "./shared";

const SEV_RANK: Record<string, number> = {
  blocker: 0, critical: 1, high: 2, medium: 3, low: 4,
};

function sevRank(s: string | undefined): number {
  return SEV_RANK[String(s ?? "medium").toLowerCase()] ?? 3;
}

function sortBySeverity<T extends { severity?: string }>(items: T[]): T[] {
  return [...items].sort((a, b) => sevRank(a.severity) - sevRank(b.severity));
}

function OptionTradeoffs({ options }: { options: ComparativeDecision["options"] }) {
  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "0.75rem", marginTop: "0.5rem" }}>
      {options.map((option) => (
        <div
          key={option.option_id}
          className="glass-panel"
          style={{
            padding: "0.75rem",
            borderLeft: option.recommended ? "3px solid var(--vds-accent, #3b82f6)" : "3px solid transparent",
          }}
        >
          <div className="text-xs text-muted" style={{ marginBottom: "0.25rem" }}>
            {option.label}
            {option.recommended ? " · recommended" : null}
          </div>
          <div className="text-sm font-semibold vds-clamp-title">{displayTitle(option.title)}</div>
          <dl
            className="text-xs text-muted"
            style={{
              display: "grid",
              gridTemplateColumns: "4.5rem 1fr",
              gap: "0.25rem 0.5rem",
              marginTop: "0.5rem",
            }}
          >
            <dt>Impact</dt>
            <dd>{option.impact}</dd>
            <dt>Risk</dt>
            <dd>{option.risk}</dd>
            <dt>Cost</dt>
            <dd>{option.cost}</dd>
            <dt>Delay</dt>
            <dd>{option.delay}</dd>
          </dl>
          <div style={{ display: "flex", gap: "0.5rem", marginTop: "0.5rem", flexWrap: "wrap" }}>
            <span className="text-xs text-muted">Confidence {(option.confidence * 100).toFixed(0)}%</span>
          </div>
        </div>
      ))}
    </div>
  );
}

function DecisionQueueWidget({ dto, profile }: BatchAWidgetProps<DecisionQueueDTO>) {
  const comparative = useMemo(
    () => sortBySeverity(dto.decisions ?? []) as ComparativeDecision[],
    [dto.decisions],
  );
  const items = useMemo(
    () => sortBySeverity(dto.items ?? []) as DecisionItem[],
    [dto.items],
  );
  const hasComparative = comparative.length > 0;

  return (
    <WidgetFrame
      title="Decision Queue"
      subtitle={hasComparative ? `${comparative.length} decisions with tradeoffs` : `Top ${dto.count}`}
    >
      {hasComparative ? (
        <PanelList
          items={comparative}
          emptyTitle="No decisions queued"
          scroll
          renderItem={(raw) => {
            const decision = raw as unknown as ComparativeDecision;
            return (
            <>
              <div className="text-sm font-semibold vds-clamp-title">{displayTitle(decision.title)}</div>
              {profile !== "executive" && decision.severity ? (
                <div style={{ marginTop: "0.35rem" }}>
                  <SeverityBadge severity={displayEnum(decision.severity, "medium")} />
                </div>
              ) : null}
              <OptionTradeoffs options={decision.options ?? []} />
            </>
            );
          }}
        />
      ) : (
        <PanelList
          items={items}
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
      )}
    </WidgetFrame>
  );
}

export default memo(DecisionQueueWidget);
