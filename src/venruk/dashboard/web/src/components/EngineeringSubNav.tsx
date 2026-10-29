"use client";

import React from "react";

import type { FaceModeId } from "@/lib/workspace-modes";

export type EngineeringSubview = FaceModeId | "pr-review";

interface EngineeringSubNavProps {
  activeModeId: FaceModeId;
  prReviewOpen: boolean;
  onModeChange: (modeId: FaceModeId) => void;
  onOpenPrReview: () => void;
}

const TABS: Array<{ id: EngineeringSubview; label: string; modeId?: FaceModeId }> = [
  { id: "engineering", label: "Overview", modeId: "engineering" },
  { id: "security", label: "Security", modeId: "security" },
  { id: "repository", label: "Repositories", modeId: "repository" },
  { id: "benchmarks", label: "Quality", modeId: "benchmarks" },
  { id: "pr-review", label: "PR Review" },
];

export default function EngineeringSubNav({
  activeModeId,
  prReviewOpen,
  onModeChange,
  onOpenPrReview,
}: EngineeringSubNavProps) {
  return (
    <nav
      aria-label="Engineering workspace views"
      className="engineering-subnav"
      style={{
        display: "flex",
        flexWrap: "wrap",
        gap: "0.35rem",
        marginBottom: "var(--space-2)",
      }}
    >
      {TABS.map((tab) => {
        const isPr = tab.id === "pr-review";
        const active = isPr ? prReviewOpen : tab.modeId === activeModeId;
        return (
          <button
            key={tab.id}
            type="button"
            className="workspace-topbar-meta-action"
            aria-current={active ? "page" : undefined}
            onClick={() => {
              if (isPr) {
                onOpenPrReview();
                return;
              }
              if (tab.modeId) {
                onModeChange(tab.modeId);
              }
            }}
            style={{
              textDecoration: "none",
              fontWeight: active ? 600 : 400,
              borderBottom: active ? "2px solid var(--primary-default)" : "2px solid transparent",
              borderRadius: 0,
              padding: "0.25rem 0.5rem",
            }}
          >
            {tab.label}
          </button>
        );
      })}
    </nav>
  );
}
