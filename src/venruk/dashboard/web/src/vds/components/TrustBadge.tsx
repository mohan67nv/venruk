"use client";

import React, { memo } from "react";

const TRUST_CONFIG: Record<string, { label: string; color: string }> = {
  human_authored_reviewed:     { label: "Human reviewed",     color: "#1D9E75" },
  human_authored_unreviewed:   { label: "Human unreviewed",   color: "#534AB7" },
  ai_generated_reviewed:       { label: "AI reviewed",        color: "#378ADD" },
  ai_generated_unreviewed:     { label: "AI unreviewed",      color: "#BA7517" },
  unknown:                     { label: "Unknown provenance", color: "#888888" },
};

interface TrustBadgeProps {
  trust: string;
}

function TrustBadge({ trust }: TrustBadgeProps) {
  const cfg = TRUST_CONFIG[trust] ?? TRUST_CONFIG.unknown;
  return (
    <span
      style={{
        display: "inline-flex",
        alignItems: "center",
        gap: "0.25rem",
        fontSize: "0.7rem",
        padding: "0.12rem 0.4rem",
        borderRadius: "999px",
        border: "1px solid",
        borderColor: `${cfg.color}44`,
        color: cfg.color,
        fontWeight: 500,
      }}
      aria-label={cfg.label}
    >
      ✓ {cfg.label}
    </span>
  );
}

export default memo(TrustBadge);
