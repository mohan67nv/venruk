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
            <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.08)" />
            <XAxis dataKey="name" tick={{ fontSize: 11 }} />
            <YAxis tick={{ fontSize: 11 }} />
            <Tooltip />
            <Bar dataKey="value" fill="#24b47e" radius={[4, 4, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </WidgetFrame>
  );
}

export default memo(RiskDistributionWidget);
