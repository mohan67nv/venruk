"use client";

import React from "react";

import FixSuggestionCard from "@/components/execution/FixSuggestionCard";
import { useRemediationActions, useRemediationQueue } from "@/lib/hooks/useExecutionQueries";
import EmptyState from "@/vds/primitives/EmptyState";
import ErrorState from "@/vds/primitives/ErrorState";
import Skeleton from "@/vds/primitives/Skeleton";

interface ExecutionQueuePanelProps {
  selectedId: string | null;
  onSelect: (remediationId: string) => void;
}

export default function ExecutionQueuePanel({ selectedId, onSelect }: ExecutionQueuePanelProps) {
  const { data: queue, isLoading, isError, error, refetch } = useRemediationQueue();
  const { approve, reject } = useRemediationActions();
  const busy = approve.isPending || reject.isPending;

  if (isLoading) {
    return <Skeleton lines={5} />;
  }

  if (isError) {
    return (
      <ErrorState
        title="Remediation queue unavailable"
        message={
          error instanceof Error
            ? error.message
            : "Requires Pro tier or higher (set Account tier in profile)."
        }
        onRetry={() => void refetch()}
      />
    );
  }

  if (!queue?.length) {
    return (
      <EmptyState
        title="No fix suggestions yet"
        description="Eligible findings from engineering scan appear here for approve-gated remediation."
      />
    );
  }

  return (
    <div style={{ display: "grid", gap: "0.75rem" }} aria-label="Execution remediation queue">
      {queue.map((record) => (
        <FixSuggestionCard
          key={record.remediation_id}
          record={record}
          selected={selectedId === record.remediation_id}
          onSelect={() => onSelect(record.remediation_id)}
          busy={busy}
          onApprove={
            record.state === "awaiting_approval"
              ? () => void approve.mutateAsync(record.remediation_id)
              : undefined
          }
          onReject={
            record.state === "awaiting_approval"
              ? () => void reject.mutateAsync({ remediationId: record.remediation_id, reason: "deferred by reviewer" })
              : undefined
          }
        />
      ))}
    </div>
  );
}
