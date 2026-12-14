"use client";

import React from "react";

import {
  SettingsLoadGate,
  SettingsPageHeader,
  SettingsStatRow,
} from "@/components/settings/SettingsAdminChrome";
import { useIntegrationWebhooks } from "@/lib/hooks/useSettingsAdmin";
import Button from "@/vds/primitives/Button";
import Card from "@/vds/primitives/Card";

/** M034 — Webhooks & alerting */
export default function WebhooksAlertingPanel() {
  const { data, isLoading, isError, error, refetch } = useIntegrationWebhooks();
  const webhooks = data?.webhooks ?? [];

  return (
    <div style={{ display: "grid", gap: "var(--space-4)" }}>
      <SettingsPageHeader
        title="Webhooks & alerting"
        subtitle="Endpoints, delivery status, and alert routing."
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
          <SettingsStatRow label="Endpoints" value={webhooks.length} />
          <SettingsStatRow label="HMAC" value="Required" />
        </div>

        <Card className="glass-panel">
          <div style={{ display: "flex", justifyContent: "space-between", gap: "1rem", flexWrap: "wrap" }}>
            <h2 className="text-sm font-semibold" style={{ margin: 0 }}>
              Webhook endpoints
            </h2>
            <Button type="button" variant="primary" disabled>
              Add webhook
            </Button>
          </div>
          {webhooks.length === 0 ? (
            <p className="text-muted" style={{ marginBottom: 0 }}>
              No webhooks configured yet. Add an endpoint to receive finding and scan events.
            </p>
          ) : (
            <ul style={{ margin: "var(--space-3) 0 0", paddingLeft: "var(--space-4)" }}>
              {webhooks.map((hook, index) => (
                <li key={String(hook.id ?? index)} style={{ marginBottom: "0.5rem" }}>
                  <strong>{String(hook.url ?? hook.id ?? `webhook-${index}`)}</strong>
                  <div className="text-muted text-sm">{JSON.stringify(hook)}</div>
                </li>
              ))}
            </ul>
          )}
        </Card>
      </SettingsLoadGate>
    </div>
  );
}
