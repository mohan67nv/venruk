"use client";

import Link from "next/link";
import React, { useEffect, useState } from "react";

import DashboardShell from "@/components/DashboardShell";
import { isOnboardingCompleted } from "@/lib/onboarding-prefs";
import type { Density, ReportProfile } from "@/lib/types";
import Card from "@/vds/primitives/Card";

interface HomeWorkspacePanelProps {
  profile: ReportProfile;
  density: Density;
}

/** Home workspace — engineering briefing hub at `/`. */
export default function HomeWorkspacePanel({ profile, density }: HomeWorkspacePanelProps) {
  const [showOnboardingCta, setShowOnboardingCta] = useState(false);

  useEffect(() => {
    setShowOnboardingCta(!isOnboardingCompleted());
  }, []);

  return (
    <div style={{ display: "grid", gap: "var(--space-3)" }}>
      {showOnboardingCta ? (
        <Card>
          <div
            style={{
              padding: "var(--space-3)",
              display: "flex",
              justifyContent: "space-between",
              alignItems: "center",
              gap: "var(--space-3)",
              flexWrap: "wrap",
            }}
          >
            <div>
              <strong>Complete Day-One setup</strong>
              <p className="text-muted" style={{ margin: "0.35rem 0 0", fontSize: "0.875rem" }}>
                Connect a repo, run your first scan, and open the governed loop in about fifteen minutes.
              </p>
            </div>
            <Link href="/onboarding" className="vds-btn vds-btn--primary">
              Start onboarding
            </Link>
          </div>
        </Card>
      ) : null}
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
