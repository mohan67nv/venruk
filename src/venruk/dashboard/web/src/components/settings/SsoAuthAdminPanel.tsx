"use client";

import React from "react";

import {
  SettingsLoadGate,
  SettingsPageHeader,
  SettingsStatRow,
} from "@/components/settings/SettingsAdminChrome";
import { useSsoAdminConfig } from "@/lib/hooks/useSettingsAdmin";
import Badge from "@/vds/primitives/Badge";
import Card from "@/vds/primitives/Card";

/** M033 — SSO / auth admin */
export default function SsoAuthAdminPanel() {
  const { data, isLoading, isError, error, refetch } = useSsoAdminConfig();
  const profile = data?.production_profile ?? {};

  return (
    <div style={{ display: "grid", gap: "var(--space-4)" }}>
      <SettingsPageHeader
        title="SSO / auth"
        subtitle="OIDC provider, session policy, and security checklist."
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
          <SettingsStatRow label="Protocol" value={<Badge>{data?.protocol ?? "—"}</Badge>} />
          <SettingsStatRow label="SAML" value={data?.saml_status ?? "—"} />
          <SettingsStatRow label="Tenant" value={data?.tenant_id ?? "—"} />
        </div>

        <Card className="glass-panel">
          <h2 className="text-sm font-semibold" style={{ marginTop: 0 }}>
            OIDC production profile
          </h2>
          <pre
            className="text-sm"
            style={{
              margin: 0,
              overflow: "auto",
              maxHeight: 360,
              padding: "0.75rem",
              borderRadius: 8,
              background: "var(--surface-raised, rgba(0,0,0,0.25))",
            }}
          >
            {JSON.stringify(profile, null, 2)}
          </pre>
        </Card>

        <Card className="glass-panel">
          <h2 className="text-sm font-semibold" style={{ marginTop: 0 }}>
            Checklist
          </h2>
          <ul style={{ margin: 0, paddingLeft: "var(--space-4)" }}>
            <li>OIDC issuer configured for production</li>
            <li>Session idle timeout enforced</li>
            <li>At least one login method remains enabled</li>
            <li>SAML 2.0 remains post-GA</li>
          </ul>
        </Card>
      </SettingsLoadGate>
    </div>
  );
}
