"use client";

import React from "react";

import {
  SettingsLoadGate,
  SettingsPageHeader,
  SettingsStatRow,
} from "@/components/settings/SettingsAdminChrome";
import { useEnterpriseLicensing } from "@/lib/hooks/useSettingsAdmin";
import Badge from "@/vds/primitives/Badge";
import Button from "@/vds/primitives/Button";
import Card from "@/vds/primitives/Card";

/** M030 — Billing & licensing admin */
export default function BillingAdminPanel() {
  const { data, isLoading, isError, error, refetch } = useEnterpriseLicensing();
  const features = data?.features ?? {};
  const usage = data?.usage ?? {};

  return (
    <div style={{ display: "grid", gap: "var(--space-4)" }}>
      <SettingsPageHeader
        title="Billing & licensing"
        subtitle="Current plan, usage meters, and entitlements from the same config as tier gates."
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
          <SettingsStatRow
            label="Current plan"
            value={<Badge>{String(data?.billing_tier ?? "—")}</Badge>}
          />
          <SettingsStatRow label="Repos max" value={usage.repos_max ?? "—"} />
          <SettingsStatRow label="Face modes max" value={usage.face_modes_max ?? "—"} />
          <SettingsStatRow label="AI ask / month" value={usage.ai_ask_monthly_limit ?? "—"} />
        </div>

        <Card className="glass-panel">
          <h2 className="text-sm font-semibold" style={{ marginTop: 0 }}>
            Feature entitlements
          </h2>
          <ul style={{ margin: 0, paddingLeft: "var(--space-4)" }}>
            {Object.entries(features)
              .slice(0, 24)
              .map(([key, value]) => (
                <li key={key} className="text-sm" style={{ marginBottom: "0.35rem" }}>
                  <code>{key}</code>: {String(value)}
                </li>
              ))}
          </ul>
        </Card>

        <div style={{ display: "flex", gap: "var(--space-2)", flexWrap: "wrap" }}>
          <Button type="button" variant="primary" disabled={!data?.stripe_portal_url}>
            Manage payment
          </Button>
          <Button type="button" variant="secondary">
            Contact sales
          </Button>
        </div>
      </SettingsLoadGate>
    </div>
  );
}
