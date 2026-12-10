"use client";

import React, { memo } from "react";

import type { BatchAWidgetProps, ArchitectureHealthDTO } from "@/lib/dtos/batch-a";
import ProgressRing from "@/vds/primitives/ProgressRing";
import SeverityBadge from "@/vds/components/SeverityBadge";
import WidgetFrame from "@/vds/primitives/WidgetFrame";

import { trendArrow } from "./shared";

function statusPct(status: string): number {
  const key = status.toLowerCase();
  if (key.includes("good") || key.includes("healthy") || key.includes("strong")) return 78;
  if (key.includes("watch") || key.includes("stable")) return 62;
  if (key.includes("risk") || key.includes("warn")) return 44;
  return 55;
}

function ArchitectureHealthWidget({ dto }: BatchAWidgetProps<ArchitectureHealthDTO>) {
  const delta = dto.health_delta_pct ?? 0;
  const deltaLabel = delta > 0 ? `↑ +${delta}%` : delta < 0 ? `↓ ${delta}%` : "─ stable";
  const score = Math.round(dto.score);
  const tone = score >= 70 ? "success" : score >= 50 ? "warning" : "danger";

  return (
    <WidgetFrame title="Architecture Health" className="mock-fidelity-enter">
      <div className="arch-health-layout">
        <ProgressRing
          value={score}
          size={108}
          stroke={11}
          tone={tone}
          label={`${score}%`}
          sublabel={dto.grade ? `Grade ${dto.grade}` : "Good"}
        />
        <div className="arch-health-meta">
          <span
            className="text-sm"
            style={{
              color:
                delta < 0
                  ? "var(--color-status-good)"
                  : delta > 0
                    ? "var(--color-status-bad)"
                    : "var(--color-status-neutral)",
            }}
          >
            {deltaLabel} from yesterday
          </span>
          <div className="arch-health-bars">
            {(dto.dimensions ?? []).map((dimension) => {
              const pct = statusPct(dimension.status);
              return (
                <a
                  key={dimension.name}
                  href={`/?mode=${dimension.mode_id}`}
                  className="arch-health-bar-row"
                  title={`Open ${dimension.mode_id} mode`}
                >
                  <span className="arch-health-bar-row__name">{dimension.name}</span>
                  <span className="arch-health-bar-row__track" aria-hidden="true">
                    <span className="arch-health-bar-row__fill" style={{ width: `${pct}%` }} />
                  </span>
                  <span className="arch-health-bar-row__meta">
                    <SeverityBadge
                      severity={dimension.status.toLowerCase().includes("risk") ? "high" : "good"}
                      label={dimension.status}
                    />
                    <span className="text-xs text-muted">
                      {trendArrow(dimension.trend)} {dimension.trend}
                    </span>
                  </span>
                </a>
              );
            })}
          </div>
          <a href="/engineering?mode=repository" className="mission-control-card__footer">
            View architecture →
          </a>
        </div>
      </div>
    </WidgetFrame>
  );
}

export default memo(ArchitectureHealthWidget);
