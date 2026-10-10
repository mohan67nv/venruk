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

export default function FixSuggestionCard({
  record,
  selected = false,
  onSelect,
  onApprove,
  onReject,
  busy = false,
}: FixSuggestionCardProps) {
  const awaiting = record.state === "awaiting_approval";

  return (
    <article
      className="glass-panel vds-widget-frame"
      style={{
        padding: "1rem",
        border: selected ? "1px solid var(--primary-default)" : undefined,
        cursor: onSelect ? "pointer" : undefined,
      }}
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
      <header style={{ display: "flex", justifyContent: "space-between", gap: "0.75rem", marginBottom: "0.5rem" }}>
        <div>
          <div className="text-sm font-bold">{record.finding_id}</div>
          <div className="text-xs text-muted">{record.state.replace(/_/g, " ")}</div>
        </div>
        <ConfidenceBadge level={record.confidence} />
      </header>
      <p className="text-sm" style={{ margin: "0 0 0.75rem" }}>
        {record.explanation || "No explanation provided."}
      </p>
      {record.fix_code ? (
        <pre
          className="text-xs"
          style={{
            margin: 0,
            padding: "0.65rem",
            borderRadius: "var(--radius-sm, 6px)",
            background: "var(--surface-highlight, rgba(255,255,255,0.04))",
            overflowX: "auto",
            maxHeight: "8rem",
          }}
        >
          {record.fix_code}
        </pre>
      ) : null}
      {awaiting && onApprove && onReject ? (
        <div style={{ display: "flex", gap: "0.5rem", marginTop: "0.75rem" }} onClick={(e) => e.stopPropagation()}>
          <Button variant="primary" size="sm" disabled={busy} onClick={onApprove}>
            Approve
          </Button>
          <Button variant="ghost" size="sm" disabled={busy} onClick={onReject}>
            Reject
          </Button>
        </div>
      ) : null}
    </article>
  );
}
