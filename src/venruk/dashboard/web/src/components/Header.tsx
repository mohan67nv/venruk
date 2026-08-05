"use client";

import React, { useEffect, useState } from "react";

import type { Density, ReportProfile } from "@/lib/types";
import { useWorkspaceTopbar } from "@/lib/hooks/useWorkspaceTopbar";
import { useNotifications } from "@/lib/hooks/useNotifications";
import type { PlatformWorkspaceId } from "@/lib/workspace-platform-routes";
import type { ExperienceSearchHit } from "@/lib/v1-api";
import type { DataFreshness } from "@/vds/components/FreshnessBadge";
import GlobalSearchBar from "@/components/GlobalSearchBar";
import NotificationsPanel from "@/components/NotificationsPanel";
import RepositorySelector from "@/components/RepositorySelector";
import ScanProgressPanel from "@/components/ScanProgressPanel";
import WorkspaceBreadcrumbs from "@/components/WorkspaceBreadcrumbs";
import WorkspaceProfileMenu from "@/components/WorkspaceProfileMenu";
import type { ScanProgressState } from "@/lib/hooks/useScanEvents";

interface HeaderProps {
  platformId: PlatformWorkspaceId;
  modeLabel: string;
  profile: ReportProfile;
  density: Density;
  onProfileChange: (profile: ReportProfile) => void;
  onDensityChange: (density: Density) => void;
  onLogout: () => void;
  onOpenCommandPalette?: () => void;
  onSearchHit?: (hit: ExperienceSearchHit) => void;
  notificationsOpen?: boolean;
  onToggleNotifications?: () => void;
  scanProgress?: ScanProgressState;
}

function useRelativeTime(isoString: string | null): string {
  const [label, setLabel] = useState("");
  useEffect(() => {
    if (!isoString) {
      setLabel("never");
      return;
    }
    const update = () => {
      const diff = Math.floor((Date.now() - new Date(isoString).getTime()) / 1000);
      if (diff < 0 || Number.isNaN(diff)) {
        setLabel("never");
        return;
      }
      if (diff < 60) setLabel(`${diff}s ago`);
      else if (diff < 3600) setLabel(`${Math.floor(diff / 60)}m ago`);
      else if (diff < 86400) setLabel(`${Math.floor(diff / 3600)}h ago`);
      else setLabel(`${Math.floor(diff / 86400)}d ago`);
    };
    update();
    const id = setInterval(update, 30_000);
    return () => clearInterval(id);
  }, [isoString]);
  return label;
}

const HEALTH_LABEL: Record<string, { label: string; color: string }> = {
  blocked: { label: "blocked", color: "var(--color-status-blocked)" },
  block: { label: "blocked", color: "var(--color-status-blocked)" },
  approval_required: { label: "approval required", color: "var(--color-status-warn)" },
  healthy: { label: "healthy", color: "var(--color-status-healthy)" },
  degraded: { label: "degraded", color: "var(--color-status-warn)" },
  critical: { label: "critical", color: "var(--color-status-critical)" },
};

function normalizeHealthStatus(status: string): string {
  const key = status.toLowerCase().replace(/\s+/g, "_");
  if (key.includes("block")) return "blocked";
  if (key.includes("approval")) return "approval_required";
  return key;
}

function MetaSep() {
  return <span className="workspace-topbar-meta-sep" aria-hidden="true">·</span>;
}

function formatFreshnessLabel(freshness: DataFreshness): string {
  const seconds = freshness.age_seconds;
  let age = `${seconds}s ago`;
  if (seconds >= 86400) age = `${Math.floor(seconds / 86400)}d ago`;
  else if (seconds >= 3600) age = `${Math.floor(seconds / 3600)}h ago`;
  else if (seconds >= 60) age = `${Math.floor(seconds / 60)}m ago`;

  if (freshness.status === "fresh") return `As of ${age}`;
  if (freshness.status === "warn") return `Stale — as of ${age}`;
  return `Very stale — as of ${age}`;
}

export default function Header({
  platformId,
  modeLabel,
  profile,
  density,
  onProfileChange,
  onDensityChange,
  onLogout,
  onOpenCommandPalette,
  onSearchHit,
  notificationsOpen = false,
  onToggleNotifications,
  scanProgress,
}: HeaderProps) {
  const { repoSlug, branch, gitCommit, healthStatus, lastScanAt, dataFreshness, activePrUrl, activePrLabel, isScanning, runScan } =
    useWorkspaceTopbar(density);
  const { unreadCount } = useNotifications();
  const lastScan = useRelativeTime(lastScanAt);
  const repoUrl = repoSlug.includes("/")
    ? `https://github.com/${repoSlug}`
    : `https://github.com/${repoSlug}`;

  const healthNormalized = healthStatus ? normalizeHealthStatus(healthStatus) : null;
  const healthCfg =
    healthNormalized && healthNormalized !== "unknown"
      ? (HEALTH_LABEL[healthNormalized] ?? { label: healthStatus.replace(/_/g, " "), color: "var(--text-muted)" })
      : null;

  return (
    <header
      className="vds-chrome-header glass-header workspace-topbar"
      style={{
        display: "flex",
        alignItems: "center",
        justifyContent: "space-between",
        gap: "0.75rem",
        padding: "0 0 0.75rem",
        flexWrap: "nowrap",
      }}
    >
      <div className="workspace-topbar-title" style={{ flex: "0 1 auto", minWidth: "7rem" }}>
        <WorkspaceBreadcrumbs platformId={platformId} modeLabel={modeLabel} />
        <h1 className="text-base font-bold" style={{ lineHeight: 1.2, margin: "0.25rem 0 0" }}>
          {modeLabel}
        </h1>
      </div>

      <div
        className="workspace-topbar-center workspace-topbar-meta"
        style={{
          flex: "1 1 0",
          justifyContent: "center",
          minWidth: 0,
        }}
      >
        <a href={repoUrl} target="_blank" rel="noreferrer" title="Open repository on GitHub" style={{ display: "none" }}>
          {repoSlug}
        </a>
        <RepositorySelector currentRepo={repoSlug} />
        <MetaSep />
        <span className="workspace-topbar-meta-mono">{branch}</span>
        {gitCommit ? (
          <>
            <MetaSep />
            <span className="workspace-topbar-meta-mono" title={`Commit ${gitCommit}`}>
              {gitCommit}
            </span>
          </>
        ) : null}
        {healthCfg ? (
          <>
            <MetaSep />
            <span style={{ color: healthCfg.color, fontWeight: 500 }}>{healthCfg.label}</span>
          </>
        ) : null}
        <MetaSep />
        <button
          type="button"
          className="workspace-topbar-meta-action"
          disabled={isScanning || scanProgress?.status === "running"}
          onClick={() => void runScan()}
          title="Run a new scan"
        >
          {isScanning || scanProgress?.status === "running" ? "Scanning…" : "Scan now"}
        </button>
        {scanProgress && scanProgress.status !== "idle" ? (
          <>
            <MetaSep />
            <ScanProgressPanel progress={scanProgress} />
          </>
        ) : null}
        <MetaSep />
        <span>
          {dataFreshness ? formatFreshnessLabel(dataFreshness as DataFreshness) : <>Last scan: {lastScan}</>}
        </span>
      </div>

      <div
        className="workspace-topbar-actions workspace-topbar-meta"
        style={{
          flex: "0 1 auto",
          justifyContent: "flex-end",
          minWidth: 0,
          position: "relative",
        }}
      >
        {activePrUrl ? (
          <>
            <a href={activePrUrl} target="_blank" rel="noreferrer" className="workspace-topbar-meta-action" style={{ textDecoration: "none" }}>
              {activePrLabel ?? "PR ↗"}
            </a>
            <MetaSep />
          </>
        ) : null}

        {onToggleNotifications ? (
          <>
            <button
              type="button"
              className="workspace-topbar-meta-action"
              aria-label={unreadCount > 0 ? `Notifications (${unreadCount} unread)` : "Notifications"}
              title="Notifications (n)"
              onClick={onToggleNotifications}
              style={{ position: "relative" }}
            >
              🔔
              {unreadCount > 0 ? (
                <span
                  aria-hidden="true"
                  style={{
                    position: "absolute",
                    top: "-0.2rem",
                    right: "-0.35rem",
                    minWidth: "1rem",
                    height: "1rem",
                    borderRadius: "999px",
                    background: "var(--color-status-critical, #ef4444)",
                    color: "#fff",
                    fontSize: "0.625rem",
                    lineHeight: "1rem",
                    textAlign: "center",
                    padding: "0 0.2rem",
                  }}
                >
                  {unreadCount > 9 ? "9+" : unreadCount}
                </span>
              ) : null}
            </button>
            <MetaSep />
            <NotificationsPanel open={notificationsOpen} onClose={onToggleNotifications} />
          </>
        ) : null}

        <button
          type="button"
          className="workspace-topbar-meta-action"
          aria-label="Open command palette"
          title="Command palette (⌘K)"
          onClick={onOpenCommandPalette}
          style={{ textDecoration: "none" }}
        >
          ⌘K
        </button>
        {onSearchHit && onOpenCommandPalette ? (
          <>
            <MetaSep />
            <GlobalSearchBar onNavigateHit={onSearchHit} onOpenPalette={onOpenCommandPalette} />
          </>
        ) : null}
        <MetaSep />
        <WorkspaceProfileMenu
          profile={profile}
          density={density}
          onProfileChange={onProfileChange}
          onDensityChange={onDensityChange}
          onLogout={onLogout}
        />
      </div>
    </header>
  );
}
