"use client";

import React from "react";

import type { Density, ReportProfile } from "@/lib/types";

interface HeaderProps {
  modeLabel: string;
  profile: ReportProfile;
  density: Density;
  onOpenCommandPalette?: () => void;
}

export default function Header({ modeLabel, profile, density, onOpenCommandPalette }: HeaderProps) {
  return (
    <header
      className="glass-header flex items-center justify-between"
      style={{ padding: "1rem 2rem" }}
    >
      <div>
        <h1 className="text-xl font-bold">{modeLabel}</h1>
        <p className="text-sm text-muted">
          Profile: {profile} · Density: {density}
        </p>
      </div>

      <div className="flex items-center gap-4">
        <button
          type="button"
          className="btn btn-secondary"
          aria-label="Open command palette"
          title="Command palette (⌘K)"
          onClick={onOpenCommandPalette}
        >
          ⌘K
        </button>
        <div style={{ position: "relative" }}>
          <svg
            width="16"
            height="16"
            viewBox="0 0 24 24"
            fill="none"
            stroke="var(--text-muted)"
            strokeWidth="2"
            strokeLinecap="round"
            strokeLinejoin="round"
            style={{ position: "absolute", left: "12px", top: "50%", transform: "translateY(-50%)" }}
          >
            <circle cx="11" cy="11" r="8" />
            <line x1="21" y1="21" x2="16.65" y2="16.65" />
          </svg>
          <input
            type="text"
            placeholder="Search (Foundation)"
            disabled
            style={{
              background: "var(--bg-surface)",
              border: "1px solid var(--border-default)",
              borderRadius: "8px",
              padding: "8px 16px 8px 36px",
              color: "var(--text-muted)",
              fontSize: "0.875rem",
              width: "280px",
              outline: "none",
            }}
          />
        </div>
      </div>
    </header>
  );
}
