"use client";

import React, { useMemo, useState } from "react";

import {
  SettingsLoadGate,
  SettingsPageHeader,
} from "@/components/settings/SettingsAdminChrome";
import { useTrustScopes } from "@/lib/hooks/useSettingsAdmin";
import Card from "@/vds/primitives/Card";

/** M031 — RBAC roles editor */
export default function RbacRolesPanel() {
  const { data, isLoading, isError, error, refetch } = useTrustScopes();
  const roles = data?.roles ?? {};
  const roleNames = Object.keys(roles).sort();
  const [selected, setSelected] = useState<string>("");
  const activeRole = selected || roleNames[0] || "";
  const activeScopes = roles[activeRole] ?? [];
  const allScopes = data?.scopes ?? [];

  const summary = useMemo(() => {
    if (!activeRole) return "Select a role to inspect scopes.";
    return `${activeRole} grants ${activeScopes.length} of ${allScopes.length} scopes.`;
  }, [activeRole, activeScopes.length, allScopes.length]);

  return (
    <div style={{ display: "grid", gap: "var(--space-4)" }}>
      <SettingsPageHeader
        title="RBAC roles"
        subtitle="System roles and scope vocabulary shared with API keys."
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
            gridTemplateColumns: "minmax(200px, 260px) minmax(0, 1fr)",
          }}
        >
          <Card className="glass-panel">
            <h2 className="text-sm font-semibold" style={{ marginTop: 0 }}>
              Roles
            </h2>
            <ul style={{ listStyle: "none", margin: 0, padding: 0 }}>
              {roleNames.map((role) => (
                <li key={role}>
                  <button
                    type="button"
                    className="sidebar-mode-link"
                    style={{ width: "100%", textAlign: "left" }}
                    aria-current={role === activeRole ? "page" : undefined}
                    onClick={() => setSelected(role)}
                  >
                    {role}
                  </button>
                </li>
              ))}
            </ul>
          </Card>
          <Card className="glass-panel">
            <h2 className="text-sm font-semibold" style={{ marginTop: 0 }}>
              Permissions matrix
            </h2>
            <p className="text-muted text-sm">{summary}</p>
            <div
              style={{
                display: "grid",
                gap: "0.35rem",
                gridTemplateColumns: "repeat(auto-fill, minmax(180px, 1fr))",
              }}
            >
              {allScopes.map((scope) => {
                const granted = activeScopes.includes(scope);
                return (
                  <div
                    key={scope}
                    className="text-sm"
                    style={{
                      padding: "0.5rem 0.65rem",
                      borderRadius: "8px",
                      border: "1px solid var(--border-subtle, rgba(255,255,255,0.1))",
                      opacity: granted ? 1 : 0.55,
                    }}
                  >
                    {granted ? "✓" : "·"} {scope}
                  </div>
                );
              })}
            </div>
          </Card>
        </div>
      </SettingsLoadGate>
    </div>
  );
}
