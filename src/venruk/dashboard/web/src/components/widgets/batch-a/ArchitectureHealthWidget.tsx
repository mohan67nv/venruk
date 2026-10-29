"use client";

import React, { memo } from "react";

import type { BatchAWidgetProps, ArchitectureHealthDTO } from "@/lib/dtos/batch-a";
import SeverityBadge from "@/vds/components/SeverityBadge";
import WidgetFrame from "@/vds/primitives/WidgetFrame";

import { trendArrow } from "./shared";

function ArchitectureHealthWidget({ dto }: BatchAWidgetProps<ArchitectureHealthDTO>) {
  const delta = dto.health_delta_pct ?? 0;
  const deltaLabel = delta > 0 ? `↑ +${delta}%` : delta < 0 ? `↓ ${delta}%` : "─ stable";

  return (
    <WidgetFrame title="Repository Health">
      <div style={{ display: "flex", alignItems: "baseline", gap: "0.75rem", flexWrap: "wrap" }}>
        <span className="text-2xl font-bold">
          {dto.grade} · {Math.round(dto.score)}/100
        </span>
        <span className="text-sm" style={{ color: delta < 0 ? "var(--color-status-good)" : delta > 0 ? "var(--color-status-bad)" : "var(--color-status-neutral)" }}>
          {deltaLabel} from yesterday
        </span>
      </div>
      <div style={{ display: "grid", gap: "0.55rem", marginTop: "0.85rem" }}>
        {(dto.dimensions ?? []).map((dimension) => (
          <a
            key={dimension.name}
            href={`/?mode=${dimension.mode_id}`}
            className="health-dimension-row"
            title={`Open ${dimension.mode_id} mode`}
          >
            <span className="health-dimension-name">{dimension.name}</span>
            <span className="health-dimension-status">
              <SeverityBadge severity={dimension.status.toLowerCase().includes("risk") ? "high" : "good"} label={dimension.status} />
            </span>
            <span className="health-dimension-trend">
              {trendArrow(dimension.trend)} {dimension.trend}
            </span>
          </a>
        ))}
      </div>
    </WidgetFrame>
  );
}

export default memo(ArchitectureHealthWidget);
