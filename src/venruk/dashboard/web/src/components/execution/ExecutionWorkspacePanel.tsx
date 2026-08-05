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
import { setVenrukTier } from "@/lib/v1-api";

/** Execution workspace — M008 approve-gated remediation. */
export default function ExecutionWorkspacePanel() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const bridge = parseExecutionBridgeParams(searchParams);
  const [selectedId, setSelectedId] = useState<string | null>(bridge.remediationId);
  const { data: queue, isLoading: queueLoading } = useRemediationQueue({ pollWhileActive: true });
  const { generate } = useRemediationActions();
  const jobEvents = useExecutionJobEvents(Boolean(selectedId));

  useEffect(() => {
    if (typeof window !== "undefined" && !window.localStorage.getItem("venruk.dogfood.tier")) {
      setVenrukTier("business", { dogfood: true });
    }
  }, []);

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

  useEffect(() => {
    if (selectedId || !queue?.length) {
      return;
    }
    setSelectedId(queue[0].remediation_id);
  }, [queue, selectedId]);

  const selected = useMemo(
    () => queue?.find((record) => record.remediation_id === selectedId) ?? null,
    [queue, selectedId],
  );

  const validation = useRemediationValidation(selectedId);

  return (
    <div className="execution-workspace">
      <header className="execution-workspace__header">
        <h2 className="execution-workspace__title">Execution</h2>
        <p className="execution-workspace__subtitle text-muted">
          Assisted fix · Approve-gated remediation · Human review required
        </p>
        {bridge.findingId ? (
          <p className="text-xs text-muted" style={{ marginTop: "0.35rem", marginBottom: 0 }}>
            Finding context: <code>{bridge.findingId}</code>
          </p>
        ) : null}
      </header>
      <div className="execution-workspace-grid">
        <section className="execution-workspace__queue" aria-label="Remediation queue">
          <div className="execution-workspace__section-head">
            <h3>Remediation queue</h3>
            <span className="text-muted">{queue?.length ?? 0} items</span>
          </div>
          <ExecutionQueuePanel selectedId={selectedId} onSelect={setSelectedId} />
          <p className="execution-workspace__footnote text-muted">
            Rejected fixes do not mutate the repository without explicit approval.
          </p>
        </section>
        <div className="execution-workspace__side">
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
