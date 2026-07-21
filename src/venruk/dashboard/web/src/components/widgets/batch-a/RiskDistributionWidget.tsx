"use client";

import React, { memo } from "react";

import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import type { BatchAWidgetProps, RiskDistributionDTO } from "@/lib/dtos/batch-a";
import WidgetFrame from "@/vds/primitives/WidgetFrame";

import ChartTooltip from "./ChartTooltip";

function RiskDistributionWidget({ dto }: BatchAWidgetProps<RiskDistributionDTO>) {
  const data = [
    { name: "Critical", value: dto.critical },
    { name: "High", value: dto.high },
    { name: "Medium", value: dto.medium },
  ];

  return (
    <WidgetFrame title="Risk Distribution" subtitle={`${dto.total} total`}>
      <div style={{ width: "100%", height: 200 }}>
        <ResponsiveContainer>
          <BarChart data={data}>
            <CartesianGrid strokeDasharray="3 3" stroke="var(--color-chart-grid)" />
            <XAxis dataKey="name" tick={{ fontSize: 11, fill: "var(--text-muted)" }} />
            <YAxis tick={{ fontSize: 11, fill: "var(--text-muted)" }} />
            <Tooltip content={<ChartTooltip />} />
            <Bar dataKey="value" fill="var(--color-chart-positive)" radius={[4, 4, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </WidgetFrame>
  );
}

export default memo(RiskDistributionWidget);
