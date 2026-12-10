"use client";

import React, { useMemo, useState } from "react";

import { SettingsPageHeader } from "@/components/settings/SettingsAdminChrome";
import Badge from "@/vds/primitives/Badge";
import Card from "@/vds/primitives/Card";
import Input from "@/vds/primitives/Input";

const PLUGINS = [
  {
    id: "semgrep-extra",
    title: "Semgrep extras",
    category: "Scanners",
    certified: true,
    blurb: "Additional Semgrep rule packs for language niches.",
  },
  {
    id: "jira-sync",
    title: "Jira sync",
    category: "Integrations",
    certified: true,
    blurb: "Bidirectional finding sync with Jira projects.",
  },
  {
    id: "custom-linter",
    title: "Community linter bridge",
    category: "Community",
    certified: false,
    blurb: "Bring your own linter output into the Venruk graph.",
  },
] as const;

/** M038 — Plugin marketplace (post-GA shell) */
export default function PluginMarketplacePanel() {
  const [query, setQuery] = useState("");
  const [certifiedOnly, setCertifiedOnly] = useState(false);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return PLUGINS.filter((plugin) => {
      if (certifiedOnly && !plugin.certified) return false;
      if (!q) return true;
      return (
        plugin.title.toLowerCase().includes(q) ||
        plugin.category.toLowerCase().includes(q) ||
        plugin.blurb.toLowerCase().includes(q)
      );
    });
  }, [certifiedOnly, query]);

  return (
    <div style={{ display: "grid", gap: "var(--space-4)" }}>
      <SettingsPageHeader
        title="Plugin marketplace"
        subtitle="Certified and community plugins. Install round-trip ships post-GA."
      />

      <Card className="glass-panel">
        <strong>Featured</strong>
        <p className="text-muted" style={{ marginBottom: 0 }}>
          Marketplace install is gated post-GA — browse catalog and shortlist plugins now.
        </p>
      </Card>

      <Card className="glass-panel">
        <div style={{ display: "flex", gap: "var(--space-3)", flexWrap: "wrap", alignItems: "end" }}>
          <label className="text-sm" style={{ flex: "1 1 220px", display: "grid", gap: "0.35rem" }}>
            Search
            <Input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Scanners, integrations…" />
          </label>
          <label className="text-sm" style={{ display: "flex", gap: "0.5rem", alignItems: "center" }}>
            <input
              type="checkbox"
              checked={certifiedOnly}
              onChange={(event) => setCertifiedOnly(event.target.checked)}
            />
            Certified only
          </label>
        </div>
      </Card>

      <div
        style={{
          display: "grid",
          gap: "var(--space-3)",
          gridTemplateColumns: "repeat(auto-fill, minmax(240px, 1fr))",
        }}
      >
        {filtered.map((plugin) => (
          <Card key={plugin.id} className="glass-panel">
            <div style={{ display: "flex", justifyContent: "space-between", gap: "0.5rem" }}>
              <strong>{plugin.title}</strong>
              <Badge>{plugin.certified ? "Certified" : "Community"}</Badge>
            </div>
            <p className="text-muted text-sm">{plugin.category}</p>
            <p style={{ marginBottom: 0 }}>{plugin.blurb}</p>
          </Card>
        ))}
      </div>
    </div>
  );
}
