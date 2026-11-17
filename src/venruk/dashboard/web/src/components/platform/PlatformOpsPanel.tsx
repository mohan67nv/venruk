"use client";

import React from "react";

import { usePlatformOpsHealth } from "@/lib/hooks/usePlatformOpsHealth";
import Card from "@/vds/primitives/Card";
import Skeleton from "@/vds/primitives/Skeleton";

/** M012 — platform operations hero for `/engineering?mode=platform`. */
export default function PlatformOpsPanel() {
  const { data, isLoading, isError } = usePlatformOpsHealth();

  if (isLoading) {
    return (
      <Card>
        <Skeleton lines={3} />
      </Card>
    );
  }

  if (isError || !data) {
    return (
      <Card>
        <h2 className="text-sm font-semibold" style={{ marginTop: 0 }}>
          Runtime health
        </h2>
        <p className="text-muted">Platform ops metrics require team tier or higher.</p>
      </Card>
    );
  }

  const health = data.health;
  const worker = data.worker;
  const slaMet = health.enterprise_sla_met ? "Met" : "At risk";

  return (
    <Card>
      <h2 className="text-sm font-semibold" style={{ marginTop: 0 }}>
        Runtime health
      </h2>
      <div
        style={{
          display: "grid",
          gap: "var(--space-3)",
          gridTemplateColumns: "repeat(auto-fit, minmax(160px, 1fr))",
          marginTop: "var(--space-2)",
        }}
      >
        <div>
          <div className="text-muted text-sm">Platform status</div>
          <div className="text-lg font-semibold">{health.status}</div>
        </div>
        <div>
          <div className="text-muted text-sm">API availability</div>
          <div className="text-lg font-semibold">{health.availability_pct.toFixed(2)}%</div>
        </div>
        <div>
          <div className="text-muted text-sm">Enterprise SLA</div>
          <div className="text-lg font-semibold">{slaMet}</div>
        </div>
        <div>
          <div className="text-muted text-sm">Error budget</div>
          <div className="text-lg font-semibold">{health.error_budget_remaining_pct.toFixed(1)}%</div>
        </div>
        <div>
          <div className="text-muted text-sm">Worker mode</div>
          <div className="text-lg font-semibold">{worker.worker_mode}</div>
        </div>
        <div>
          <div className="text-muted text-sm">Queue depth</div>
          <div className="text-lg font-semibold">{worker.queue_depth ?? "—"}</div>
        </div>
        <div>
          <div className="text-muted text-sm">DLQ count</div>
          <div className="text-lg font-semibold">{worker.dlq_count}</div>
        </div>
        <div>
          <div className="text-muted text-sm">Max retries</div>
          <div className="text-lg font-semibold">{data.max_job_attempts}</div>
        </div>
      </div>
    </Card>
  );
}
