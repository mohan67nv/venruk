"use client";

import { Info, Palette, Sparkles } from "lucide-react";
import React, { useState } from "react";

import {
  Badge,
  Button,
  Card,
  Dialog,
  Drawer,
  EmptyState,
  Input,
  Skeleton,
  Table,
  Tabs,
  ToastProvider,
  Tooltip,
  useToast,
  useVenrukTheme,
} from "@/vds";

const SAMPLE_ROWS = [
  { id: "1", name: "auth-service", status: "healthy" },
  { id: "2", name: "billing-api", status: "degraded" },
];

function VdsPreviewContent() {
  const { themeId, setThemeId, themes } = useVenrukTheme();
  const { pushToast } = useToast();
  const [dialogOpen, setDialogOpen] = useState(false);
  const [drawerOpen, setDrawerOpen] = useState(false);

  return (
    <main style={{ padding: "var(--space-4)", maxWidth: "960px", margin: "0 auto" }}>
      <header style={{ marginBottom: "var(--space-4)" }}>
        <h1 className="font-bold text-2xl flex items-center gap-2">
          <Palette size={24} aria-hidden="true" />
          Venruk Design System Preview
        </h1>
        <p className="text-muted" style={{ marginTop: "var(--space-1)" }}>
          P-01 primitive fixture — tokens, themes, motion, accessibility baseline.
        </p>
      </header>

      <Card title="Theme" subtitle="Persisted preference, no flash on load">
        <label className="flex flex-col gap-2" style={{ maxWidth: "16rem" }}>
          <span className="text-sm font-medium">Active theme</span>
          <select
            className="vds-input"
            value={themeId}
            onChange={(event) => setThemeId(event.target.value as typeof themeId)}
            aria-label="Select theme"
          >
            {themes.map((theme) => (
              <option key={theme.id} value={theme.id}>
                {theme.label}
              </option>
            ))}
          </select>
        </label>
      </Card>

      <div style={{ marginTop: "var(--space-3)" }}>
        <Tabs
          ariaLabel="VDS primitive groups"
          items={[
            {
              id: "actions",
              label: "Actions",
              panel: (
                <div className="flex flex-wrap gap-2" style={{ paddingTop: "var(--space-2)" }}>
                  <Button>Primary</Button>
                  <Button variant="secondary">Secondary</Button>
                  <Button variant="ghost">Ghost</Button>
                  <Button variant="danger">Danger</Button>
                  <Tooltip label="Contextual help">
                    <Button variant="ghost" aria-label="More information">
                      <Info size={16} aria-hidden="true" />
                    </Button>
                  </Tooltip>
                  <Button onClick={() => pushToast({ title: "Saved", description: "Preference updated." })}>
                    Show toast
                  </Button>
                  <Button variant="secondary" onClick={() => setDialogOpen(true)}>
                    Open dialog
                  </Button>
                  <Button variant="secondary" onClick={() => setDrawerOpen(true)}>
                    Open drawer
                  </Button>
                </div>
              ),
            },
            {
              id: "forms",
              label: "Forms",
              panel: (
                <div style={{ paddingTop: "var(--space-2)", maxWidth: "20rem" }}>
                  <Input label="Repository URL" placeholder="https://github.com/org/repo" hint="Used for first scan." />
                </div>
              ),
            },
            {
              id: "data",
              label: "Data",
              panel: (
                <div style={{ paddingTop: "var(--space-2)" }}>
                  <Table
                    caption="Service health sample"
                    getRowKey={(row) => row.id}
                    columns={[
                      { key: "name", header: "Service", render: (row) => row.name },
                      {
                        key: "status",
                        header: "Status",
                        render: (row) => (
                          <Badge tone={row.status === "healthy" ? "primary" : "danger"}>{row.status}</Badge>
                        ),
                      },
                    ]}
                    rows={SAMPLE_ROWS}
                  />
                </div>
              ),
            },
            {
              id: "states",
              label: "States",
              panel: (
                <div style={{ paddingTop: "var(--space-2)", display: "grid", gap: "var(--space-2)" }}>
                  <EmptyState title="No scans yet" description="Run venruk scan to populate this workspace." />
                  <Skeleton lines={3} />
                  <div className="vds-motion-execution" aria-hidden="true" />
                  <div className="flex items-center gap-2">
                    <Sparkles size={16} className="vds-motion-loading" aria-hidden="true" />
                    <span className="text-sm text-muted">Thinking…</span>
                  </div>
                </div>
              ),
            },
          ]}
        />
      </div>

      <Dialog
        open={dialogOpen}
        title="Confirm action"
        description="Dialogs use focus trap and Escape to close."
        onClose={() => setDialogOpen(false)}
      >
        <Button onClick={() => setDialogOpen(false)}>Confirm</Button>
      </Dialog>

      <Drawer open={drawerOpen} title="Details panel" onClose={() => setDrawerOpen(false)}>
        <p className="text-sm text-muted">Drawer for secondary workflows without leaving context.</p>
      </Drawer>
    </main>
  );
}

export default function VdsPreviewPage() {
  return (
    <ToastProvider>
      <VdsPreviewContent />
    </ToastProvider>
  );
}
