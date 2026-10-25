"use client";

import React from "react";

import type { PlatformWorkspaceId } from "@/lib/workspace-platform-routes";
import { getPlatformWorkspace } from "@/lib/workspace-platform-routes";
import EmptyState from "@/vds/primitives/EmptyState";

interface PlatformWorkspacePanelProps {
  platformId: PlatformWorkspaceId;
}

export default function PlatformWorkspacePanel({ platformId }: PlatformWorkspacePanelProps) {
  const workspace = getPlatformWorkspace(platformId);

  return (
    <div style={{ display: "grid", gap: "var(--space-3)" }}>
      <header>
        <h2 className="text-xl font-bold" style={{ margin: 0 }}>
          {workspace.label}
        </h2>
        <p className="text-muted" style={{ marginTop: "var(--space-1)" }}>
          {workspace.description}
        </p>
      </header>
      <EmptyState
        title={`${workspace.label} workspace`}
        description="P-02 shell scaffold — deep workspace content ships in P-03…P-05. Navigation, auth, and search are wired."
      />
    </div>
  );
}
