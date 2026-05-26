"use client";

import React, { useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";

import type { Density, ReportProfile } from "@/lib/types";
import { fetchWorkspaceMeta } from "@/lib/bff-fetch";

interface WorkspaceMeta {
  repo_slug: string;
  branch: string;
  health_status: string;
  last_scan_at: string | null;
  active_pr_url: string | null;
}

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
  approval_required: { label: "approval required", color: "#BA7517", symbol: "▲" },
  blocked:           { label: "blocked",            color: "#E24B4A", symbol: "●" },
  healthy:           { label: "healthy",             color: "#1D9E75", symbol: "✓" },
  degraded:          { label: "degraded",            color: "#BA7517", symbol: "▲" },
  critical:          { label: "critical",            color: "#E24B4A", symbol: "●" },
};

function HealthChip({ status }: { status: string }) {
  const cfg = HEALTH_CHIP[status.toLowerCase()] ?? { label: status, color: "#8b949e", symbol: "◆" };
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
      }}
    >
      <span aria-hidden="true">{cfg.symbol}</span>
      {cfg.label}
    </span>
  );
}

export default function Header({ modeLabel, profile, density, onOpenCommandPalette }: HeaderProps) {
  const { data: meta } = useQuery<WorkspaceMeta | null>({
    queryKey: ["workspace", "meta"],
    queryFn: async () => {
      const res = await fetchWorkspaceMeta();
      if (!res.ok) return null;
      const json = (await res.json()) as { repo_slug?: string; branch?: string; health_status?: string; last_scan_at?: string | null; active_pr_url?: string | null };
      return {
        repo_slug: json.repo_slug ?? "",
        branch: json.branch ?? "main",
        health_status: json.health_status ?? "unknown",
        last_scan_at: json.last_scan_at ?? null,
        active_pr_url: json.active_pr_url ?? null,
      };
    },
    staleTime: 30_000,
    refetchInterval: 60_000,
  });

  const lastScan = useRelativeTime(meta?.last_scan_at ?? null);
  const repoUrl = meta?.repo_slug
    ? `https://github.com/${meta.repo_slug}`
    : null;

  return (
    <header
      className="glass-header"
      style={{
        display: "grid",
        gridTemplateColumns: "1fr auto 1fr",
        alignItems: "center",
        padding: "0.75rem 1.5rem",
        gap: "1rem",
      }}
    >
      {/* LEFT — mode + profile/density */}
      <div>
        <h1 className="text-base font-bold" style={{ lineHeight: 1.2 }}>{modeLabel}</h1>
        <p className="text-xs text-muted">
          {profile} · {density}
        </p>
      </div>

      {/* CENTRE — repo context */}
      <div
        style={{
          display: "flex",
          alignItems: "center",
          gap: "0.75rem",
          fontSize: "0.8rem",
          color: "var(--text-muted)",
          flexWrap: "nowrap",
        }}
      >
        {meta?.repo_slug ? (
          <a
            href={repoUrl ?? `https://github.com/${meta.repo_slug}`}
            target="_blank"
            rel="noreferrer"
            style={{
              display: "flex",
              alignItems: "center",
              gap: "0.35rem",
              color: "var(--text-default)",
              fontWeight: 500,
              textDecoration: "none",
              fontSize: "0.8rem",
            }}
            title="Open repository on GitHub"
          >
            {/* repo icon */}
            <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <path d="M9 19c-5 1.5-5-2.5-7-3m14 6v-3.87a3.37 3.37 0 0 0-.94-2.61c3.14-.35 6.44-1.54 6.44-7A5.44 5.44 0 0 0 20 4.77 5.07 5.07 0 0 0 19.91 1S18.73.65 16 2.48a13.38 13.38 0 0 0-7 0C6.27.65 5.09 1 5.09 1A5.07 5.07 0 0 0 5 4.77a5.44 5.44 0 0 0-1.5 3.78c0 5.42 3.3 6.61 6.44 7A3.37 3.37 0 0 0 9 18.13V22"/>
            </svg>
            {meta.repo_slug}
          </a>
        ) : null}

        {meta?.branch ? (
          <span
            style={{
              display: "flex",
              alignItems: "center",
              gap: "0.3rem",
              padding: "0.15rem 0.5rem",
              borderRadius: "6px",
              background: "var(--bg-surface)",
              border: "1px solid var(--border-default)",
              fontFamily: "monospace",
              fontSize: "0.75rem",
            }}
          >
            {/* branch icon */}
            <svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
              <line x1="6" y1="3" x2="6" y2="15"/>
              <circle cx="18" cy="6" r="3"/>
              <circle cx="6" cy="18" r="3"/>
              <path d="M18 9a9 9 0 0 1-9 9"/>
            </svg>
            {meta.branch}
          </span>
        ) : null}

        {meta?.health_status && meta.health_status !== "unknown" ? (
          <HealthChip status={meta.health_status} />
        ) : null}

        <span style={{ color: "var(--text-muted)", fontSize: "0.75rem", whiteSpace: "nowrap" }}>
          Last scan: {lastScan || "—"}
        </span>

        <button
          type="button"
          style={{
            display: "flex",
            alignItems: "center",
            gap: "0.3rem",
            padding: "0.25rem 0.65rem",
            borderRadius: "6px",
            border: "1px solid var(--border-default)",
            background: "var(--bg-surface)",
            color: "var(--text-default)",
            fontSize: "0.75rem",
            fontWeight: 500,
            cursor: "pointer",
            whiteSpace: "nowrap",
          }}
          title="Run a new scan"
          onClick={() => void fetch("/api/sync")}
        >
          Scan now
        </button>
      </div>

      {/* RIGHT — PR link + ⌘K + search */}
      <div className="flex items-center gap-3" style={{ justifyContent: "flex-end" }}>
        {meta?.active_pr_url ? (
          <a
            href={meta.active_pr_url}
            target="_blank"
            rel="noreferrer"
            className="btn btn-secondary"
            style={{ fontSize: "0.75rem", textDecoration: "none" }}
          >
            PR ↗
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
              width: "200px",
              outline: "none",
            }}
          />
        </div>
      </div>
    </header>
  );
}
