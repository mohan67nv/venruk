"use client";

import React from "react";

import DashboardShell from "@/components/DashboardShell";
import type { Density, ReportProfile } from "@/lib/types";

interface HomeWorkspacePanelProps {
  profile: ReportProfile;
  density: Density;
}

/** Home workspace — engineering briefing hub at `/`. */
export default function HomeWorkspacePanel({ profile, density }: HomeWorkspacePanelProps) {
  return (
    <div style={{ display: "grid", gap: "var(--space-3)" }}>
      <header>
        <h2 className="text-xl font-bold" style={{ margin: 0 }}>
          Home
        </h2>
        <p className="text-muted" style={{ marginTop: "var(--space-1)" }}>
          Engineering briefing, quick actions, and recent activity.
        </p>
      </header>
      <DashboardShell viewKind="engineering" profile={profile} density={density} />
    </div>
  );
}
