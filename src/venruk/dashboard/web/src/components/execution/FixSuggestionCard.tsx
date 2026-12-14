"use client";

import React from "react";

import ConfidenceBadge from "@/vds/components/ConfidenceBadge";
import { Button } from "@/vds";
import type { RemediationRecord } from "@/lib/execution-api";

interface FixSuggestionCardProps {
  record: RemediationRecord;
  selected?: boolean;
  onSelect?: () => void;
  onApprove?: () => void;
  onReject?: () => void;
  busy?: boolean;
}

function statusTone(state: string): string {
  if (state === "awaiting_approval") return "warn";
  if (state === "approved") return "good";
  if (state === "rejected" || state === "failed") return "critical";
  return "neutral";
}

export default function FixSuggestionCard({
  record,
  selected = false,
  onSelect,
  onApprove,
  onReject,
  busy = false,
}: FixSuggestionCardProps) {
  const awaiting = record.state === "awaiting_approval";
  const tone = statusTone(record.state);

  return (
    <article
      className={`execution-fix-card glass-panel${selected ? " execution-fix-card--selected" : ""}`}
      onClick={onSelect}
      onKeyDown={
        onSelect
          ? (event) => {
              if (event.key === "Enter" || event.key === " ") {
                event.preventDefault();
                onSelect();
              }
            }
          : undefined
      }
      role={onSelect ? "button" : undefined}
      tabIndex={onSelect ? 0 : undefined}
      aria-label={`Fix suggestion for finding ${record.finding_id}`}
    >
      <header className="execution-fix-card__head">
        <div>
          <div className="execution-fix-card__id">{record.finding_id}</div>
          <div className={`execution-fix-card__state execution-fix-card__state--${tone}`}>
            <span className="execution-fix-card__dot" aria-hidden="true" />
            {record.state.replace(/_/g, " ")}
          </div>
        </div>
        <ConfidenceBadge level={record.confidence} />
      </header>
      <p className="execution-fix-card__body">{record.explanation || "No explanation provided."}</p>
      {record.fix_code ? (
        <pre className="execution-fix-card__code">{record.fix_code}</pre>
      ) : null}
      {awaiting && onApprove && onReject ? (
        <div className="execution-fix-card__actions" onClick={(event) => event.stopPropagation()}>
          <Button variant="primary" size="sm" disabled={busy} onClick={onApprove}>
            Approve
          </Button>
          <Button variant="ghost" size="sm" disabled={busy} onClick={onReject}>
            Reject
          </Button>
        </div>
      ) : null}
      {record.state === "approved" && record.approved_by ? (
        <p className="execution-fix-card__meta text-muted">
          Approved · {record.approved_by}
          {record.updated_at ? ` · ${new Date(record.updated_at).toLocaleString()}` : ""}
        </p>
      ) : null}
    </article>
  );
}
