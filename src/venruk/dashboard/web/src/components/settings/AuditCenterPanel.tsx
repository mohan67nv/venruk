"use client";

import React, { useMemo, useState } from "react";

import {
  SettingsLoadGate,
  SettingsPageHeader,
  SettingsStatRow,
} from "@/components/settings/SettingsAdminChrome";
import { useTrustAudit } from "@/lib/hooks/useSettingsAdmin";
import Button from "@/vds/primitives/Button";
import Card from "@/vds/primitives/Card";
import Input from "@/vds/primitives/Input";

/** M032 — Audit center */
export default function AuditCenterPanel() {
  const { data, isLoading, isError, error, refetch } = useTrustAudit(100);
  const [filter, setFilter] = useState("");
  const [expanded, setExpanded] = useState<number | null>(null);
  const events = data?.events ?? [];

  const filtered = useMemo(() => {
    const q = filter.trim().toLowerCase();
    if (!q) return events;
    return events.filter((event) => JSON.stringify(event).toLowerCase().includes(q));
  }, [events, filter]);

  return (
    <div style={{ display: "grid", gap: "var(--space-4)" }}>
      <SettingsPageHeader
        title="Audit center"
        subtitle="Immutable event log — filters apply to table and export payload."
      />
      <SettingsLoadGate
        isLoading={isLoading}
        isError={isError}
        error={error}
        onRetry={() => void refetch()}
      >
        <div
          style={{
            display: "grid",
            gap: "var(--space-3)",
            gridTemplateColumns: "repeat(auto-fit, minmax(140px, 1fr))",
          }}
        >
          <SettingsStatRow label="Events" value={data?.count ?? 0} />
          <SettingsStatRow label="Filtered" value={filtered.length} />
          <SettingsStatRow label="Retention" value="Immutable" />
        </div>

        <Card className="glass-panel">
          <div style={{ display: "flex", gap: "var(--space-2)", flexWrap: "wrap", alignItems: "end" }}>
            <label className="text-sm" style={{ flex: "1 1 220px", display: "grid", gap: "0.35rem" }}>
              Filter
              <Input
                value={filter}
                onChange={(event) => setFilter(event.target.value)}
                placeholder="action, actor, resource…"
              />
            </label>
            <Button
              type="button"
              variant="secondary"
              onClick={() => {
                window.open("/v1/api/trust/audit/export?format=json", "_blank", "noopener,noreferrer");
              }}
            >
              Export JSON
            </Button>
            <Button
              type="button"
              variant="secondary"
              onClick={() => {
                window.open("/v1/api/trust/audit/export?format=csv", "_blank", "noopener,noreferrer");
              }}
            >
              Export CSV
            </Button>
          </div>
        </Card>

        <Card className="glass-panel">
          {filtered.length === 0 ? (
            <p className="text-muted" style={{ margin: 0 }}>
              No audit events yet.
            </p>
          ) : (
            <ul style={{ listStyle: "none", margin: 0, padding: 0 }}>
              {filtered.map((event, index) => {
                const action = String(event.action ?? event.event_type ?? "event");
                const when = String(event.ts ?? event.timestamp ?? "—");
                const open = expanded === index;
                return (
                  <li
                    key={`${action}-${index}`}
                    style={{
                      borderBottom: "1px solid var(--border-subtle, rgba(255,255,255,0.08))",
                      padding: "0.65rem 0",
                    }}
                  >
                    <button
                      type="button"
                      onClick={() => setExpanded(open ? null : index)}
                      style={{
                        background: "transparent",
                        border: 0,
                        color: "inherit",
                        width: "100%",
                        textAlign: "left",
                        cursor: "pointer",
                      }}
                    >
                      <strong>{action}</strong>
                      <span className="text-muted text-sm" style={{ marginLeft: "0.75rem" }}>
                        {when}
                      </span>
                    </button>
                    {open ? (
                      <pre
                        className="text-sm"
                        style={{
                          margin: "0.5rem 0 0",
                          overflow: "auto",
                          maxHeight: 240,
                          padding: "0.75rem",
                          borderRadius: 8,
                          background: "var(--surface-raised, rgba(0,0,0,0.25))",
                        }}
                      >
                        {JSON.stringify(event, null, 2)}
                      </pre>
                    ) : null}
                  </li>
                );
              })}
            </ul>
          )}
        </Card>
      </SettingsLoadGate>
    </div>
  );
}
