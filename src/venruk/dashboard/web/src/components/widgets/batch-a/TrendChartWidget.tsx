"use client";

import React, { memo } from "react";

import type { BatchAWidgetProps, TrendSeriesDTO } from "@/lib/dtos/batch-a";
import EmptyState from "@/vds/primitives/EmptyState";
import WidgetFrame from "@/vds/primitives/WidgetFrame";

import { trendArrow } from "./shared";

function TrendChartWidget({ dto }: BatchAWidgetProps<TrendSeriesDTO>) {
  const windows = dto.windows ?? [];
  const target = dto.target ?? 90;

  if (!windows.length) {
    return (
      <WidgetFrame title={dto.label ?? "Engineering Progress"}>
        <EmptyState title="No progress data" description="Historical series appears after multiple scans." />
      </WidgetFrame>
    );
  }

  return (
    <WidgetFrame title="Engineering Progress" subtitle={`Target ${target}`}>
      <div style={{ display: "grid", gap: "0.65rem" }}>
        {windows.map((window) => (
          <div key={window.label} className="engineering-progress-row">
            <span className="engineering-progress-label">{window.label}</span>
            <div className="engineering-progress-track">
              <div
                className="engineering-progress-fill"
                style={{ width: `${Math.min(100, Math.round((window.value / target) * 100))}%` }}
              />
              <span className="engineering-progress-value">{window.value}</span>
            </div>
            <span className="engineering-progress-delta">
              {trendArrow(window.trend)} {window.delta >= 0 ? `+${window.delta}` : window.delta}
            </span>
          </div>
        ))}
      </div>
    </WidgetFrame>
  );
}

export default memo(TrendChartWidget);
