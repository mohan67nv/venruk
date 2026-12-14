"use client";

import Link from "next/link";
import React from "react";

import { SettingsPageHeader } from "@/components/settings/SettingsAdminChrome";
import Card from "@/vds/primitives/Card";

const SECTIONS = [
  {
    id: "integrations",
    href: "/settings/integrations",
    title: "Integration hub",
    blurb: "Connect GitHub, Slack, Jira, and SIEM exports.",
    mock: "M021",
  },
  {
    id: "policies",
    href: "/settings/policies",
    title: "Policy rules",
    blurb: "Domain-scoped CI gates for org and repository boundaries.",
    mock: "M022",
  },
  {
    id: "suppressions",
    href: "/settings/suppressions",
    title: "Suppressions",
    blurb: "Governed exceptions with expiry and audit trail.",
    mock: "M036",
  },
  {
    id: "billing",
    href: "/settings/billing",
    title: "Billing & licensing",
    blurb: "Plan, usage meters, and entitlements.",
    mock: "M030",
  },
  {
    id: "roles",
    href: "/settings/roles",
    title: "RBAC roles",
    blurb: "Roles, scopes, and permission matrix.",
    mock: "M031",
  },
  {
    id: "audit",
    href: "/settings/audit",
    title: "Audit center",
    blurb: "Immutable event log with export.",
    mock: "M032",
  },
  {
    id: "security",
    href: "/settings/security",
    title: "SSO / auth",
    blurb: "OIDC provider, session policy, and checklist.",
    mock: "M033",
  },
  {
    id: "webhooks",
    href: "/settings/webhooks",
    title: "Webhooks & alerting",
    blurb: "Endpoints, delivery log, and alert rules.",
    mock: "M034",
  },
  {
    id: "api-keys",
    href: "/settings/api-keys",
    title: "API keys",
    blurb: "Portal keys, scopes, and rotation policy.",
    mock: "M037",
  },
  {
    id: "marketplace",
    href: "/settings/marketplace",
    title: "Plugin marketplace",
    blurb: "Certified and community plugins (post-GA).",
    mock: "M038",
  },
] as const;

/** Settings hub — replaces empty PlatformWorkspacePanel for /settings. */
export default function SettingsHubPanel() {
  return (
    <div className="settings-hub" style={{ display: "grid", gap: "var(--space-4)" }}>
      <SettingsPageHeader
        title="Settings"
        subtitle="Profile, integrations, governance, and workspace administration."
      />
      <div
        style={{
          display: "grid",
          gap: "var(--space-3)",
          gridTemplateColumns: "repeat(auto-fill, minmax(240px, 1fr))",
        }}
      >
        {SECTIONS.map((section) => (
          <Link key={section.id} href={section.href} style={{ textDecoration: "none", color: "inherit" }}>
            <div className="settings-hub-card" style={{ height: "100%" }}>
              <Card className="glass-panel">
                <div style={{ display: "flex", justifyContent: "space-between", gap: "0.5rem" }}>
                  <strong>{section.title}</strong>
                  <span className="text-muted text-sm">{section.mock}</span>
                </div>
                <p className="text-muted" style={{ marginBottom: 0, marginTop: "var(--space-2)" }}>
                  {section.blurb}
                </p>
              </Card>
            </div>
          </Link>
        ))}
      </div>
    </div>
  );
}
