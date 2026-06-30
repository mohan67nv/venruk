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
    <>
      <div
        style={{
          height: "100%",
          display: "flex",
          flexDirection: "column",
          minHeight: 0,
        }}
      >
      <div className="flex items-center gap-2" style={{ padding: "1.5rem 1.5rem 0", flexShrink: 0 }}>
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
        <span className="font-bold text-lg sidebar-brand-label">Venruk</span>
      </div>

      <nav
        aria-label="Workspace modes"
        style={{
          display: "flex",
          flexDirection: "column",
          gap: "0.35rem",
          padding: "1.5rem",
          flex: 1,
          overflowY: "auto",
          minHeight: 0,
        }}
      >
        {modes.map((mode) => (
          <SidebarLink
            key={mode.modeId}
            active={mode.modeId === activeModeId}
            onClick={() => onModeChange(mode.modeId)}
            icon={<ModeIcon modeId={mode.modeId} />}
          >
            {mode.label}
          </SidebarLink>
        ))}
      </nav>

      <div
        style={{
          flexShrink: 0,
          display: "flex",
          flexDirection: "column",
          gap: "0.75rem",
          padding: "1rem 1.5rem 1.5rem",
          borderTop: "1px solid var(--border-default)",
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
      </div>
    </>
  );
}

function SidebarLink({
  children,
  icon,
  active = false,
  onClick,
}: {
  children: React.ReactNode;
  icon: React.ReactNode;
  active?: boolean;
  onClick: () => void;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      title={String(children)}
      className={`sidebar-mode-link${active ? " sidebar-mode-link--active" : ""}`}
      aria-current={active ? "page" : undefined}
    >
      <span className="sidebar-mode-icon" aria-hidden="true">
        {icon}
      </span>
      <span className="sidebar-mode-label">{children}</span>
    </button>
  );
}

function ModeIcon({ modeId }: { modeId: FaceModeId }) {
  const props = {
    width: 18,
    height: 18,
    viewBox: "0 0 24 24",
    fill: "none",
    stroke: "currentColor",
    strokeWidth: 1.75,
    strokeLinecap: "round" as const,
    strokeLinejoin: "round" as const,
  };

  switch (modeId) {
    case "engineering":
      return (
        <svg {...props}>
          <path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z" />
        </svg>
      );
    case "executive":
      return (
        <svg {...props}>
          <path d="M3 3v18h18" />
          <path d="M7 16l4-8 4 4 6-10" />
        </svg>
      );
    case "security":
      return (
        <svg {...props}>
          <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />
        </svg>
      );
    case "platform":
      return (
        <svg {...props}>
          <rect x="2" y="3" width="20" height="6" rx="1" />
          <rect x="2" y="15" width="20" height="6" rx="1" />
          <path d="M6 9v6M18 9v6" />
        </svg>
      );
    case "fleet":
      return (
        <svg {...props}>
          <rect x="3" y="3" width="7" height="7" rx="1" />
          <rect x="14" y="3" width="7" height="7" rx="1" />
          <rect x="3" y="14" width="7" height="7" rx="1" />
          <rect x="14" y="14" width="7" height="7" rx="1" />
        </svg>
      );
    case "repository":
      return (
        <svg {...props}>
          <path d="M4 20h16a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2h-7.93a2 2 0 0 1-1.66-.9l-.82-1.2A2 2 0 0 0 7.93 3H4a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2z" />
        </svg>
      );
    case "compliance":
      return (
        <svg {...props}>
          <path d="M9 11l3 3L22 4" />
          <path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11" />
        </svg>
      );
    case "workflow":
      return (
        <svg {...props}>
          <circle cx="6" cy="6" r="3" />
          <circle cx="18" cy="12" r="3" />
          <circle cx="6" cy="18" r="3" />
          <path d="M8.5 7.5L15.5 10.5M8.5 16.5L15.5 13.5" />
        </svg>
      );
    case "trends":
      return (
        <svg {...props}>
          <path d="M22 7l-8.5 8.5-5-5L2 17" />
          <path d="M16 7h6v6" />
        </svg>
      );
    case "benchmarks":
      return (
        <svg {...props}>
          <path d="M12 20V10" />
          <path d="M18 20V4" />
          <path d="M6 20v-4" />
        </svg>
      );
    default:
      return (
        <svg {...props}>
          <circle cx="12" cy="12" r="9" />
        </svg>
      );
  }
}
