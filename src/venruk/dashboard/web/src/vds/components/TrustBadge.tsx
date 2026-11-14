"use client";

import React, { memo } from "react";

const TRUST_CONFIG: Record<string, { label: string; color: string }> = {
  human_authored_reviewed:     { label: "Human reviewed",     color: "var(--color-status-good)" },
  human_authored_unreviewed:   { label: "Human unreviewed",   color: "var(--color-status-human)" },
  ai_generated_reviewed:       { label: "AI reviewed",        color: "var(--color-status-ai)" },
  ai_generated_unreviewed:     { label: "AI unreviewed",      color: "var(--color-status-warn)" },
  unknown:                     { label: "Unknown provenance", color: "var(--color-status-unknown)" },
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
        borderColor: `color-mix(in srgb, ${cfg.color} 28%, transparent)`,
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
