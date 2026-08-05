"use client";

import React, { useMemo } from "react";

import {
  SettingsLoadGate,
  SettingsPageHeader,
  SettingsStatRow,
} from "@/components/settings/SettingsAdminChrome";
import { useIntegrationsCatalog } from "@/lib/hooks/useSettingsAdmin";
import Badge from "@/vds/primitives/Badge";
import Button from "@/vds/primitives/Button";
import Card from "@/vds/primitives/Card";
import Input from "@/vds/primitives/Input";

/** M021 — Integration hub */
export default function IntegrationHubPanel() {
  const { data, isLoading, isError, error, refetch } = useIntegrationsCatalog();
  const [query, setQuery] = React.useState("");

  const integrations = data?.integrations ?? [];
  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return integrations;
    return integrations.filter(
      (item) => item.label.toLowerCase().includes(q) || item.id.toLowerCase().includes(q),
    );
  }, [integrations, query]);

  const counts = useMemo(() => {
    const by: Record<string, number> = {};
    for (const item of integrations) {
      by[item.status] = (by[item.status] ?? 0) + 1;
    }
    return by;
  }, [integrations]);

  return (
    <div style={{ display: "grid", gap: "var(--space-4)" }}>
      <SettingsPageHeader
        title="Integration hub"
        subtitle="Connect providers and watch ecosystem health across connectors."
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
          <SettingsStatRow label="Available" value={counts.available ?? 0} />
          <SettingsStatRow label="Beta" value={counts.beta ?? 0} />
          <SettingsStatRow label="Planned" value={counts.planned ?? 0} />
        </div>

        <Card className="glass-panel">
          <label className="text-sm" style={{ display: "grid", gap: "var(--space-1)" }}>
            Search integrations
            <Input
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder="GitHub, Slack, SIEM…"
            />
          </label>
        </Card>

        <div
          style={{
            display: "grid",
            gap: "var(--space-3)",
            gridTemplateColumns: "repeat(auto-fill, minmax(220px, 1fr))",
          }}
        >
          {filtered.map((item) => (
            <Card key={item.id} className="glass-panel">
              <div style={{ display: "flex", justifyContent: "space-between", gap: "0.5rem" }}>
                <strong>{item.label}</strong>
                <Badge>{item.status}</Badge>
              </div>
              <p className="text-muted text-sm">{item.id}</p>
              <Button type="button" variant="secondary" disabled={item.status === "planned"}>
                {item.status === "planned" ? "Coming soon" : "Configure"}
              </Button>
            </Card>
          ))}
        </div>
      </SettingsLoadGate>
    </div>
  );
}
