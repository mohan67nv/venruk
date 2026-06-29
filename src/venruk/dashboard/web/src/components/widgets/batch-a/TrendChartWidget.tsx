"use client";

import React, { memo } from "react";

import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import type { BatchAWidgetProps, TrendSeriesDTO } from "@/lib/dtos/batch-a";
import EmptyState from "@/vds/primitives/EmptyState";
import WidgetFrame from "@/vds/primitives/WidgetFrame";

import ChartTooltip from "./ChartTooltip";

function TrendChartWidget({ dto }: BatchAWidgetProps<TrendSeriesDTO>) {
  const points = dto.points ?? [];
  if (!points.length) {
    return (
      <WidgetFrame title={dto.label ?? "Trend"}>
        <EmptyState title="No trend data" description="Historical series appears after multiple scans." />
      </WidgetFrame>
    );
  }

  const data = points.map((point) => ({
    at: point.at,
    value: Number(point.value),
  }));

  return (
    <WidgetFrame title={dto.label ?? "Trend"} subtitle={dto.trend ? `Trend: ${dto.trend}` : undefined}>
      <div style={{ width: "100%", height: 220 }}>
        <ResponsiveContainer>
          <LineChart data={data}>
            <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.08)" />
            <XAxis dataKey="at" tick={{ fontSize: 10 }} hide />
            <YAxis tick={{ fontSize: 10, fill: "var(--text-muted)" }} />
            <Tooltip content={<ChartTooltip />} />
            <Line type="monotone" dataKey="value" stroke="#24b47e" strokeWidth={2} dot={false} />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </WidgetFrame>
  );
}

export default memo(TrendChartWidget);
