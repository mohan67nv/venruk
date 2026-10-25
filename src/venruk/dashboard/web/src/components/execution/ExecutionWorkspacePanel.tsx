"use client";

import React, { useEffect, useMemo, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";

import ExecutionQueuePanel from "@/components/execution/ExecutionQueuePanel";
import ExecutionTimelinePanel from "@/components/execution/ExecutionTimelinePanel";
import ExecutionValidationPanel from "@/components/execution/ExecutionValidationPanel";
import { parseExecutionBridgeParams } from "@/lib/execution-bridge";
import { useExecutionJobEvents } from "@/lib/hooks/useExecutionJobEvents";
import {
  useRemediationActions,
  useRemediationQueue,
  useRemediationValidation,
} from "@/lib/hooks/useExecutionQueries";

export default function ExecutionWorkspacePanel() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const bridge = parseExecutionBridgeParams(searchParams);
  const [selectedId, setSelectedId] = useState<string | null>(bridge.remediationId);
  const { data: queue, isLoading: queueLoading } = useRemediationQueue({ pollWhileActive: true });
  const { generate } = useRemediationActions();
  const jobEvents = useExecutionJobEvents(Boolean(selectedId));

  useEffect(() => {
    if (bridge.remediationId) {
      setSelectedId(bridge.remediationId);
      return;
    }
    if (!bridge.findingId || !queue?.length) {
      return;
    }
    const match = queue.find((record) => record.finding_id === bridge.findingId);
    if (match) {
      setSelectedId(match.remediation_id);
    }
  }, [bridge.findingId, bridge.remediationId, queue]);

  useEffect(() => {
    if (!bridge.findingId || queueLoading || generate.isPending) {
      return;
    }
    const existing = queue?.find((record) => record.finding_id === bridge.findingId);
    if (existing) {
      return;
    }
    void generate
      .mutateAsync(bridge.findingId)
      .then((record) => {
        setSelectedId(record.remediation_id);
        const params = new URLSearchParams(searchParams.toString());
        params.set("remediation_id", record.remediation_id);
        router.replace(`/execution?${params.toString()}`);
      })
      .catch(() => {
        /* queue may stay empty — user sees empty state */
      });
  }, [bridge.findingId, generate, queue, queueLoading, router, searchParams]);

  const selected = useMemo(
    () => queue?.find((record) => record.remediation_id === selectedId) ?? null,
    [queue, selectedId],
  );

  const validation = useRemediationValidation(selectedId);

  return (
    <div className="execution-workspace" style={{ display: "grid", gap: "1.25rem" }}>
      <header>
        <h2 className="text-xl font-bold" style={{ margin: 0 }}>
          Execution
        </h2>
        <p className="text-muted" style={{ marginTop: "var(--space-1)" }}>
          Assisted fix, validation, and approve-gated remediation — human review required before merge.
        </p>
        {bridge.findingId ? (
          <p className="text-xs text-muted" style={{ marginTop: "0.35rem", marginBottom: 0 }}>
            Finding context: <code>{bridge.findingId}</code>
          </p>
        ) : null}
      </header>
      <div
        className="execution-workspace-grid"
        style={{
          display: "grid",
          gridTemplateColumns: "minmax(0, 1.2fr) minmax(0, 0.8fr)",
          gap: "1rem",
          alignItems: "start",
        }}
      >
        <ExecutionQueuePanel selectedId={selectedId} onSelect={setSelectedId} />
        <div style={{ display: "grid", gap: "1rem" }}>
          <ExecutionTimelinePanel record={selected} live={jobEvents.connected} />
          <ExecutionValidationPanel
            loading={validation.isLoading || validation.isFetching}
            error={validation.error instanceof Error ? validation.error : null}
            validation={validation.data ?? null}
            onRetry={() => void validation.refetch()}
          />
        </div>
      </div>
    </div>
  );
}
