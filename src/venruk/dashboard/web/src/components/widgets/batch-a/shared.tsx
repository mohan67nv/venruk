"use client";

import React from "react";

import EmptyState from "@/vds/primitives/EmptyState";

export function trendTone(trend: string): "good" | "warn" | "bad" | "neutral" {
  const value = trend.toLowerCase();
  if (value.includes("up") || value.includes("improv")) return "good";
  if (value.includes("down") || value.includes("declin")) return "bad";
  if (value.includes("warn") || value.includes("urgent")) return "warn";
  return "neutral";
}

export function trendArrow(trend: string): string {
  const value = trend.toLowerCase();
  if (value.includes("up") || value.includes("improv")) return "↑";
  if (value.includes("down") || value.includes("declin")) return "↓";
  return "─";
}

export const RECOMMENDATION_GROUP_LABELS: Record<string, string> = {
  quick_wins: "Quick Wins",
  high_impact: "High Impact",
  architecture: "Architecture",
  security: "Security",
  delivery: "Delivery",
};

export function widgetId(widget: Record<string, unknown>): string {
  return String(widget.widget_id ?? widget.id ?? widget.type ?? "unknown");
}

/** Recover human title if backend/cache still sends a Python repr string. */
export function displayTitle(value: unknown, max = 160): string {
  const text = String(value ?? "").trim();
  if (!text || text === "undefined") {
    return "Recommendation";
  }
  if (text.includes("GovernedRecommendation(") || text.includes("SpecialistRecommendation(")) {
    const quoted = text.match(/title='([^']+)'/);
    if (quoted?.[1]) {
      return quoted[1].slice(0, max);
    }
    return "Recommendation";
  }
  // Strip internal governance/specialist prefixes that must never reach the UI
  if (text.startsWith("Governance assessment for")) {
    return "—";
  }
  let title = text.replace(/^\[[^\]]+Specialist\]\s*/i, "");
  title = title.replace(/^Remediate dependency:\s*/i, "Remediate ");
  title = title.replace(/^Remediate:\s*(?:Vulnerable dependency|License issue):\s*/i, "Remediate ");
  title = title.replace(/^Remediate:\s*/i, "Remediate ");
  return title.slice(0, max);
}

/** Normalize enum repr like "RecommendationPriority.P2: 'p2'" → "p2". */
export function displayEnum(value: unknown, fallback = "—"): string {
  const text = String(value ?? "").trim();
  if (!text || text === "undefined") {
    return fallback;
  }
  const quoted = text.match(/'([^']+)'\s*\)?$/);
  if (quoted?.[1]) {
    return quoted[1];
  }
  if (text.includes(".")) {
    const tail = text.split(".").pop();
    if (tail && tail.length <= 12) {
      return tail.toLowerCase();
    }
  }
  return text.slice(0, 24);
}

export function StatGrid({
  items,
  columns = 2,
}: {
  items: Array<{ label: string; value: string | number }>;
  columns?: number;
}) {
  return (
    <div
      style={{
        display: "grid",
        gridTemplateColumns: `repeat(${columns}, minmax(0, 1fr))`,
        gap: "0.75rem",
      }}
    >
      {items.map((item) => (
        <div key={item.label}>
          <div className="text-xs text-muted">{item.label}</div>
          <div className="text-lg font-semibold">{item.value}</div>
        </div>
      ))}
    </div>
  );
}

export function PanelList({
  items,
  emptyTitle,
  renderItem,
  scroll = false,
}: {
  items: unknown[];
  emptyTitle: string;
  renderItem: (item: Record<string, unknown>, index: number) => React.ReactNode;
  scroll?: boolean;
}) {
  if (!items.length) {
    return <EmptyState title={emptyTitle} description="Run venruk scan to populate this panel." />;
  }
  return (
    <ul
      className={scroll ? "vds-scroll-panel" : undefined}
      style={{ listStyle: "none", margin: 0, padding: 0, display: "grid", gap: "0.75rem", minWidth: 0 }}
    >
      {items.map((item, index) => (
        <li key={index} className="vds-list-item">
          {renderItem(item as Record<string, unknown>, index)}
        </li>
      ))}
    </ul>
  );
}
