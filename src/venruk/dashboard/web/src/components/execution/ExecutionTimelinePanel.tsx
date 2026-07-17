"use client";

import React from "react";

import type { RemediationRecord } from "@/lib/execution-api";
import EmptyState from "@/vds/primitives/EmptyState";

const STATE_COLORS: Record<string, string> = {
  awaiting_approval: "var(--color-status-warn)",
  approved: "var(--color-status-good)",
  rejected: "var(--color-status-critical)",
  failed: "var(--color-status-critical)",
  validating: "var(--primary-default)",
  generating: "var(--color-status-neutral)",
};

function formatWhen(at: string): string {
  const parsed = Date.parse(at);
  if (Number.isNaN(parsed)) {
    return at;
  }
  return new Date(parsed).toLocaleString(undefined, {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

interface ExecutionTimelinePanelProps {
  record: RemediationRecord | null;
  live?: boolean;
}

export default function ExecutionTimelinePanel({ record, live = false }: ExecutionTimelinePanelProps) {
  if (!record) {
    return (
      <EmptyState
        title="Select a fix suggestion"
        description="Timeline and validation details appear for the selected remediation."
      />
    );
  }

  const transitions = record.transitions ?? [];
  const events =
    transitions.length > 0
      ? transitions
      : [
          { at: record.created_at, label: "Created", state: record.state },
          { at: record.updated_at, label: "Updated", state: record.state },
        ];

  return (
    <section className="glass-panel" aria-label="Execution timeline" style={{ padding: "1rem" }}>
      <div style={{ display: "flex", justifyContent: "space-between", gap: "0.5rem", marginBottom: "0.75rem" }}>
        <h3 className="text-sm font-bold" style={{ margin: 0 }}>
          Execution timeline
        </h3>
        {live ? (
          <span className="text-xs text-muted" aria-live="polite">
            Live
          </span>
        ) : null}
      </div>
      <ul className="engineering-timeline-list execution-timeline-list">
        {events.map((event, index) => {
          const state = String(event.state ?? event.label ?? "event");
          const label = String(event.label ?? state);
          const at = String(event.at ?? event.timestamp ?? "");
          return (
            <li key={`${label}-${index}`} className="engineering-timeline-item">
              <span className="engineering-timeline-time">{at ? formatWhen(at) : "—"}</span>
              <span
                className="engineering-timeline-dot"
                style={{ background: STATE_COLORS[state] ?? "var(--color-status-neutral)" }}
                aria-hidden="true"
              />
              <span className="engineering-timeline-label">{label}</span>
            </li>
          );
        })}
      </ul>
      {record.explanation ? (
        <p className="text-xs text-muted" style={{ marginTop: "0.75rem", marginBottom: 0 }}>
          {record.explanation}
        </p>
      ) : null}
      {record.pr_url ? (
        <p className="text-xs text-muted" style={{ marginTop: "0.5rem", marginBottom: 0 }}>
          PR:{" "}
          <a href={record.pr_url} target="_blank" rel="noreferrer">
            {record.pr_url}
          </a>
        </p>
      ) : null}
    </section>
  );
}
