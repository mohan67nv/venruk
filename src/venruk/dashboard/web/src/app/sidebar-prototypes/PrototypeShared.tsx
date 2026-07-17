"use client";

import React, { useEffect, useRef, useState } from "react";

import { useVenrukThemeOptional } from "@/vds/themes/ThemeProvider";
import type { VenrukThemeId } from "@/vds/themes";
import { isVenrukThemeId } from "@/vds/themes";

export type ProfileDensity = "summary" | "standard" | "forensic";
export type ProfileRole = "developer" | "lead" | "executive" | "compliance";

export function ProfileMenu() {
  const [open, setOpen] = useState(false);
  const [role, setRole] = useState<ProfileRole>("developer");
  const [density, setDensity] = useState<ProfileDensity>("standard");
  const [org, setOrg] = useState("acme-engineering");
  const themeCtx = useVenrukThemeOptional();
  const wrapRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!open) return;
    const onDoc = (event: MouseEvent) => {
      if (!wrapRef.current?.contains(event.target as Node)) {
        setOpen(false);
      }
    };
    document.addEventListener("mousedown", onDoc);
    return () => document.removeEventListener("mousedown", onDoc);
  }, [open]);

  return (
    <div className="sidebar-prototype-profile-wrap" ref={wrapRef}>
      <button
        type="button"
        className="sidebar-prototype-profile-btn"
        aria-expanded={open}
        aria-haspopup="menu"
        onClick={() => setOpen((value) => !value)}
        title="Account menu"
      >
        MG
      </button>
      {open ? (
        <div className="sidebar-prototype-profile-menu" role="menu">
          <div className="sidebar-prototype-profile-head">
            <strong>Maya Gupta</strong>
            <span>maya@acme.dev · Pro tier</span>
          </div>
          <label className="sidebar-prototype-profile-field">
            Profile
            <select value={role} onChange={(event) => setRole(event.target.value as ProfileRole)}>
              <option value="developer">Developer</option>
              <option value="lead">Lead</option>
              <option value="executive">Executive</option>
              <option value="compliance">Compliance</option>
            </select>
          </label>
          <label className="sidebar-prototype-profile-field">
            Density
            <select
              value={density}
              onChange={(event) => setDensity(event.target.value as ProfileDensity)}
            >
              <option value="summary">Summary</option>
              <option value="standard">Standard</option>
              <option value="forensic">Forensic</option>
            </select>
          </label>
          {themeCtx ? (
            <label className="sidebar-prototype-profile-field">
              Theme
              <select
                value={themeCtx.themeId}
                onChange={(event) => {
                  const next = event.target.value;
                  if (isVenrukThemeId(next)) {
                    themeCtx.setThemeId(next);
                  }
                }}
              >
                {themeCtx.themes.map((theme) => (
                  <option key={theme.id} value={theme.id}>
                    {theme.label}
                  </option>
                ))}
              </select>
            </label>
          ) : null}
          <label className="sidebar-prototype-profile-field">
            Organization
            <select value={org} onChange={(event) => setOrg(event.target.value)}>
              <option value="acme-engineering">Acme Engineering</option>
              <option value="acme-platform">Acme Platform</option>
              <option value="personal">Personal workspace</option>
            </select>
          </label>
          <div className="sidebar-prototype-profile-actions">
            <button type="button">Account settings</button>
            <button type="button" className="danger">
              Sign out
            </button>
          </div>
        </div>
      ) : null}
    </div>
  );
}

export function DummyContent({
  optionLabel,
  selection,
  segment,
  notes,
}: {
  optionLabel: string;
  selection: string;
  segment: string;
  notes?: string;
}) {
  return (
    <div className="sidebar-prototype-content-card">
      <h2>{selection}</h2>
      <p>
        Dummy preview for <strong>{optionLabel}</strong>. This route is isolated from the production
        dashboard — click sidebar items to preview navigation feel only.
      </p>
      {notes ? <p style={{ marginTop: "0.75rem" }}>{notes}</p> : null}
      <div className="sidebar-prototype-content-meta">
        <span className="sidebar-prototype-pill">Segment: {segment}</span>
        <span className="sidebar-prototype-pill">Selection: {selection}</span>
        <span className="sidebar-prototype-pill">Temp prototype</span>
      </div>
    </div>
  );
}

export function NavButton({
  label,
  active,
  compact,
  onClick,
  onMouseEnter,
  icon,
}: {
  label: string;
  active?: boolean;
  compact?: boolean;
  onClick: () => void;
  onMouseEnter?: () => void;
  icon?: React.ReactNode;
}) {
  return (
    <button
      type="button"
      className={`sidebar-prototype-link${active ? " sidebar-prototype-link--active" : ""}${
        compact ? " sidebar-prototype-link--compact" : ""
      }`}
      onClick={onClick}
      onMouseEnter={onMouseEnter}
      title={label}
      aria-current={active ? "page" : undefined}
    >
      {icon ? <span className="sidebar-prototype-icon">{icon}</span> : null}
      <span className="sidebar-prototype-link-label">{label}</span>
    </button>
  );
}

export function PowerUserStrip({ onSelect }: { onSelect: (id: string) => void }) {
  return (
    <div className="sidebar-prototype-footer-strip">
      <button type="button" className="sidebar-prototype-footer-btn" onClick={() => onSelect("Copilot")}>
        Copilot
      </button>
      <button
        type="button"
        className="sidebar-prototype-footer-btn"
        onClick={() => onSelect("Notifications")}
      >
        Notifications
      </button>
      <button
        type="button"
        className="sidebar-prototype-footer-btn"
        onClick={() => onSelect("Command palette (⌘K)")}
      >
        ⌘K
      </button>
    </div>
  );
}

export function iconForNav(id: string) {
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

  switch (id) {
    case "home":
      return (
        <svg {...props}>
          <path d="M3 10.5 12 3l9 7.5" />
          <path d="M5 9.5V20h14V9.5" />
        </svg>
      );
    case "engineering":
      return (
        <svg {...props}>
          <path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z" />
        </svg>
      );
    case "execution":
      return (
        <svg {...props}>
          <circle cx="6" cy="6" r="3" />
          <circle cx="18" cy="12" r="3" />
          <circle cx="6" cy="18" r="3" />
          <path d="M8.5 7.5 15.5 10.5M8.5 16.5 15.5 13.5" />
        </svg>
      );
    case "knowledge":
      return (
        <svg {...props}>
          <path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20" />
          <path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z" />
        </svg>
      );
    case "organization":
      return (
        <svg {...props}>
          <rect x="3" y="3" width="7" height="7" rx="1" />
          <rect x="14" y="3" width="7" height="7" rx="1" />
          <rect x="3" y="14" width="7" height="7" rx="1" />
          <rect x="14" y="14" width="7" height="7" rx="1" />
        </svg>
      );
    case "settings":
      return (
        <svg {...props}>
          <circle cx="12" cy="12" r="3" />
          <path d="M12 1v2M12 21v2M4.22 4.22l1.42 1.42M18.36 18.36l1.42 1.42M1 12h2M21 12h2M4.22 19.78l1.42-1.42M18.36 5.64l1.42-1.42" />
        </svg>
      );
    case "copilot":
      return (
        <svg {...props}>
          <path d="M12 3a7 7 0 0 1 7 7c0 2.5-1.2 4.7-3 6.1V21l-4-2-4 2v-4.9A7 7 0 0 1 5 10a7 7 0 0 1 7-7z" />
        </svg>
      );
    case "notifications":
      return (
        <svg {...props}>
          <path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9" />
          <path d="M13.73 21a2 2 0 0 1-3.46 0" />
        </svg>
      );
    default:
      return (
        <svg {...props}>
          <circle cx="12" cy="12" r="4" />
        </svg>
      );
  }
}

export type { VenrukThemeId };
