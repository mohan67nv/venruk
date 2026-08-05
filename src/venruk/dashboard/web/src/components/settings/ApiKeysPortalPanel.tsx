"use client";

import React from "react";

import {
  SettingsLoadGate,
  SettingsPageHeader,
  SettingsStatRow,
} from "@/components/settings/SettingsAdminChrome";
import { useApiKeys } from "@/lib/hooks/useSettingsAdmin";
import Button from "@/vds/primitives/Button";
import Card from "@/vds/primitives/Card";

/** M037 — API keys portal */
export default function ApiKeysPortalPanel() {
  const { data, isLoading, isError, error, refetch } = useApiKeys();
  const keys = data?.api_keys ?? [];

  return (
    <div style={{ display: "grid", gap: "var(--space-4)" }}>
      <SettingsPageHeader
        title="API keys"
        subtitle="Portal-managed keys with shared scope vocabulary — JWT/OIDC preferred at GA."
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
            gridTemplateColumns: "repeat(auto-fit, minmax(160px, 1fr))",
          }}
        >
          <SettingsStatRow label="Keys" value={keys.length} />
          <SettingsStatRow label="Rotation (days)" value={data?.rotation_policy_days ?? "—"} />
        </div>

        <Card className="glass-panel">
          <div style={{ display: "flex", justifyContent: "space-between", gap: "1rem", flexWrap: "wrap" }}>
            <h2 className="text-sm font-semibold" style={{ margin: 0 }}>
              API keys table
            </h2>
            <Button type="button" variant="primary" disabled>
              Create API key
            </Button>
          </div>
          {keys.length === 0 ? (
            <p className="text-muted" style={{ marginBottom: 0 }}>
              {data?.note ?? "No portal keys yet."}
            </p>
          ) : (
            <ul style={{ margin: "var(--space-3) 0 0", paddingLeft: "var(--space-4)" }}>
              {keys.map((key, index) => (
                <li key={String(key.id ?? index)}>{JSON.stringify(key)}</li>
              ))}
            </ul>
          )}
        </Card>

        <Card className="glass-panel">
          <h2 className="text-sm font-semibold" style={{ marginTop: 0 }}>
            Example snippet
          </h2>
          <pre className="text-sm" style={{ margin: 0, overflow: "auto" }}>
{`curl -H "Authorization: Bearer $VENRUK_API_KEY" \\
  https://api.venruk.dev/v1/api/workspace/view/engineering`}
          </pre>
        </Card>
      </SettingsLoadGate>
    </div>
  );
}
