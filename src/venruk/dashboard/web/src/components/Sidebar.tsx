"use client";

import React from "react";

import type { Density, ReportProfile } from "@/lib/types";
import type { FaceModeId, FaceModeRegistration } from "@/lib/workspace-modes";

interface SidebarProps {
  modes: readonly FaceModeRegistration[];
  activeModeId: FaceModeId;
  profile: ReportProfile;
  density: Density;
  onModeChange: (modeId: FaceModeId) => void;
  onProfileChange: (profile: ReportProfile) => void;
  onDensityChange: (density: Density) => void;
  onCycleProfile: () => void;
  onCycleDensity: () => void;
}

export default function Sidebar({
  modes,
  activeModeId,
  profile,
  density,
  onModeChange,
  onProfileChange,
  onDensityChange,
}: SidebarProps) {
  return (
    <aside
      style={{
        width: "260px",
        borderRight: "1px solid var(--border-default)",
        padding: "1.5rem",
        display: "flex",
        flexDirection: "column",
      }}
    >
      <div className="flex items-center gap-2" style={{ marginBottom: "2rem" }}>
        <div
          style={{
            width: "32px",
            height: "32px",
            borderRadius: "8px",
            background: "var(--primary-default)",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
          }}
        >
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M22 12h-4l-3 9L9 3l-3 9H2" />
          </svg>
        </div>
        <span className="font-bold text-lg">Venruk</span>
      </div>

      <nav style={{ display: "flex", flexDirection: "column", gap: "0.5rem" }}>
        {modes.map((mode) => (
          <SidebarLink
            key={mode.modeId}
            active={mode.modeId === activeModeId}
            onClick={() => onModeChange(mode.modeId)}
          >
            {mode.label}
          </SidebarLink>
        ))}
      </nav>

      <div
        style={{
          marginTop: "auto",
          display: "flex",
          flexDirection: "column",
          gap: "0.75rem",
          paddingTop: "1.5rem",
        }}
      >
        <label className="text-xs text-muted">
          Profile
          <select
            className="btn btn-secondary"
            style={{ width: "100%", marginTop: "0.35rem" }}
            value={profile}
            onChange={(event) => onProfileChange(event.target.value as ReportProfile)}
          >
            <option value="developer">Developer</option>
            <option value="lead">Lead</option>
            <option value="executive">Executive</option>
            <option value="compliance">Compliance</option>
          </select>
        </label>
        <label className="text-xs text-muted">
          Density
          <select
            className="btn btn-secondary"
            style={{ width: "100%", marginTop: "0.35rem" }}
            value={density}
            onChange={(event) => onDensityChange(event.target.value as Density)}
          >
            <option value="summary">Summary</option>
            <option value="standard">Standard</option>
            <option value="forensic">Forensic</option>
          </select>
        </label>
      </div>
    </aside>
  );
}

function SidebarLink({
  children,
  active = false,
  onClick,
}: {
  children: React.ReactNode;
  active?: boolean;
  onClick: () => void;
}) {
  const bg = active ? "var(--bg-surface-active)" : "transparent";
  const color = active ? "var(--text-default)" : "var(--text-muted)";

  return (
    <button
      type="button"
      onClick={onClick}
      style={{
        display: "flex",
        alignItems: "center",
        gap: "0.75rem",
        padding: "0.5rem 0.75rem",
        borderRadius: "6px",
        background: bg,
        color,
        transition: "all var(--transition-fast)",
        fontSize: "0.875rem",
        fontWeight: active ? 600 : 500,
        border: "none",
        textAlign: "left",
        width: "100%",
      }}
    >
      {children}
    </button>
  );
}
