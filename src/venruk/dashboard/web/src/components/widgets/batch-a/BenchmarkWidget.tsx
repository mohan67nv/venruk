"use client";

import React, { memo } from "react";

import type { BatchAWidgetProps, BenchmarkDTO } from "@/lib/dtos/batch-a";
import WidgetFrame from "@/vds/primitives/WidgetFrame";

function BenchmarkWidget({ dto }: BatchAWidgetProps<BenchmarkDTO>) {
  return (
    <WidgetFrame title="Benchmark">
      <div className="text-2xl font-bold">{dto.grade}</div>
      <div className="text-sm text-muted">Score {dto.score}</div>
    </WidgetFrame>
  );
}

export default memo(BenchmarkWidget);
