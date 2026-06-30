"use client";

import React, { useEffect, useState } from "react";

import type { Density, ReportProfile } from "@/lib/types";
import { useWorkspaceTopbar } from "@/lib/hooks/useWorkspaceTopbar";
import FreshnessBadge, { type DataFreshness } from "@/vds/components/FreshnessBadge";

interface HeaderProps {
  modeLabel: string;
  profile: ReportProfile;
  density: Density;
  onOpenCommandPalette?: () => void;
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

const HEALTH_CHIP: Record<string, { label: string; color: string; symbol: string }> = {
  blocked: { label: "blocked", color: "#E24B4A", symbol: "●" },
  block: { label: "blocked", color: "#E24B4A", symbol: "●" },
  approval_required: { label: "approval required", color: "#BA7517", symbol: "▲" },
  healthy: { label: "healthy", color: "#1D9E75", symbol: "✓" },
  degraded: { label: "degraded", color: "#BA7517", symbol: "▲" },
  critical: { label: "critical", color: "#E24B4A", symbol: "●" },
};

function normalizeHealthStatus(status: string): string {
  const key = status.toLowerCase().replace(/\s+/g, "_");
  if (key.includes("block")) return "blocked";
  if (key.includes("approval")) return "approval_required";
  return key;
}

function HealthChip({ status }: { status: string }) {
  const normalized = normalizeHealthStatus(status);
  const cfg = HEALTH_CHIP[normalized] ?? {
    label: status.replace(/_/g, " "),
    color: "#8b949e",
    symbol: "◆",
  };
  return (
    <span
      style={{
        display: "inline-flex",
        alignItems: "center",
        gap: "0.3rem",
        fontSize: "0.75rem",
        fontWeight: 500,
        padding: "0.2rem 0.6rem",
        borderRadius: "999px",
        border: `1px solid ${cfg.color}55`,
        color: cfg.color,
        background: `${cfg.color}11`,
        whiteSpace: "nowrap",
      }}
    >
      <span aria-hidden="true">{cfg.symbol}</span>
      {cfg.label}
    </span>
  );
}

export default function Header({ modeLabel, profile, density, onOpenCommandPalette }: HeaderProps) {
  const { repoSlug, branch, gitCommit, healthStatus, lastScanAt, dataFreshness, activePrUrl, activePrLabel, isScanning, runScan } =
    useWorkspaceTopbar(density);
  const lastScan = useRelativeTime(lastScanAt);
  const repoUrl = repoSlug.includes("/")
    ? `https://github.com/${repoSlug}`
    : `https://github.com/${repoSlug}`;

  return (
    <header
      className="glass-header workspace-topbar"
      style={{
        display: "flex",
        alignItems: "center",
        justifyContent: "space-between",
        gap: "1rem",
        padding: "0.75rem 1.5rem",
        flexWrap: "wrap",
      }}
    >
      {/* LEFT */}
      <div style={{ flex: "0 0 auto", minWidth: "140px" }}>
        <h1 className="text-base font-bold" style={{ lineHeight: 1.2, margin: 0 }}>
          {modeLabel}
        </h1>
        <p className="text-xs text-muted" style={{ margin: "0.15rem 0 0" }}>
          Profile: {profile} · Density: {density}
        </p>
      </div>

      {/* CENTRE */}
      <div
        className="workspace-topbar-center"
        style={{
          flex: "1 1 420px",
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          gap: "0.65rem",
          flexWrap: "wrap",
          minWidth: 0,
        }}
      >
        <a
          href={repoUrl}
          target="_blank"
          rel="noreferrer"
          style={{
            display: "inline-flex",
            alignItems: "center",
            gap: "0.35rem",
            color: "var(--text-default)",
            fontWeight: 500,
            textDecoration: "none",
            fontSize: "0.8rem",
            whiteSpace: "nowrap",
          }}
          title="Open repository on GitHub"
        >
          <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M9 19c-5 1.5-5-2.5-7-3m14 6v-3.87a3.37 3.37 0 0 0-.94-2.61c3.14-.35 6.44-1.54 6.44-7A5.44 5.44 0 0 0 20 4.77 5.07 5.07 0 0 0 19.91 1S18.73.65 16 2.48a13.38 13.38 0 0 0-7 0C6.27.65 5.09 1 5.09 1A5.07 5.07 0 0 0 5 4.77a5.44 5.44 0 0 0-1.5 3.78c0 5.42 3.3 6.61 6.44 7A3.37 3.37 0 0 0 9 18.13V22" />
          </svg>
          {repoSlug}
        </a>

        <span
          style={{
            display: "inline-flex",
            alignItems: "center",
            gap: "0.3rem",
            padding: "0.15rem 0.5rem",
            borderRadius: "6px",
            background: "var(--bg-surface)",
            border: "1px solid var(--border-default)",
            fontFamily: "monospace",
            fontSize: "0.75rem",
            whiteSpace: "nowrap",
          }}
        >
          <svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
            <line x1="6" y1="3" x2="6" y2="15" />
            <circle cx="18" cy="6" r="3" />
            <circle cx="6" cy="18" r="3" />
            <path d="M18 9a9 9 0 0 1-9 9" />
          </svg>
          {branch}
        </span>

        {gitCommit ? (
          <span
            style={{
              display: "inline-flex",
              alignItems: "center",
              padding: "0.15rem 0.5rem",
              borderRadius: "6px",
              background: "var(--bg-surface)",
              border: "1px solid var(--border-default)",
              fontFamily: "monospace",
              fontSize: "0.75rem",
              color: "var(--text-muted)",
              whiteSpace: "nowrap",
            }}
            title={`Commit ${gitCommit}`}
          >
            {gitCommit}
          </span>
        ) : null}

        {healthStatus && healthStatus !== "unknown" ? (
          <HealthChip status={healthStatus} />
        ) : null}

        <button
          type="button"
          disabled={isScanning}
          onClick={() => void runScan()}
          style={{
            display: "inline-flex",
            alignItems: "center",
            gap: "0.35rem",
            padding: "0.25rem 0.65rem",
            borderRadius: "6px",
            border: "1px solid var(--border-default)",
            background: "var(--bg-surface)",
            color: "var(--text-default)",
            fontSize: "0.75rem",
            fontWeight: 500,
            cursor: isScanning ? "wait" : "pointer",
            whiteSpace: "nowrap",
            opacity: isScanning ? 0.7 : 1,
          }}
          title="Run a new scan"
        >
          {isScanning ? (
            <span
              style={{
                width: "0.75rem",
                height: "0.75rem",
                border: "2px solid var(--border-default)",
                borderTopColor: "var(--primary-default)",
                borderRadius: "50%",
                animation: "workspace-spin 0.8s linear infinite",
              }}
            />
          ) : null}
          {isScanning ? "Scanning…" : "Scan now"}
        </button>

        <span style={{ color: "var(--text-muted)", fontSize: "0.75rem", whiteSpace: "nowrap" }}>
          {dataFreshness ? (
            <FreshnessBadge freshness={dataFreshness as DataFreshness} />
          ) : (
            <>Last scan: {lastScan}</>
          )}
        </span>
      </div>

      {/* RIGHT */}
      <div
        style={{
          flex: "0 0 auto",
          display: "flex",
          alignItems: "center",
          gap: "0.65rem",
          justifyContent: "flex-end",
          minWidth: "200px",
        }}
      >
        {activePrUrl ? (
          <a
            href={activePrUrl}
            target="_blank"
            rel="noreferrer"
            className="btn btn-secondary"
            style={{ fontSize: "0.75rem", textDecoration: "none" }}
          >
            {activePrLabel ?? "PR ↗"}
          </a>
        ) : null}

        <button
          type="button"
          className="btn btn-secondary"
          aria-label="Open command palette"
          title="Command palette (⌘K)"
          onClick={onOpenCommandPalette}
          style={{ fontSize: "0.8rem", padding: "0.35rem 0.65rem" }}
        >
          ⌘K
        </button>

        <div style={{ position: "relative" }}>
          <svg
            width="14"
            height="14"
            viewBox="0 0 24 24"
            fill="none"
            stroke="var(--text-muted)"
            strokeWidth="2"
            strokeLinecap="round"
            strokeLinejoin="round"
            style={{ position: "absolute", left: "10px", top: "50%", transform: "translateY(-50%)" }}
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
              padding: "6px 14px 6px 30px",
              color: "var(--text-muted)",
              fontSize: "0.8rem",
              width: "180px",
              outline: "none",
            }}
          />
        </div>
      </div>
    </header>
  );
}
