"use client";

import Link from "next/link";
import React, { useEffect, useMemo, useState } from "react";

import { isOnboardingCompleted } from "@/lib/onboarding-prefs";
import { useWorkspaceAuth } from "@/lib/workspace-auth";
import { useWorkspaceTopbar } from "@/lib/hooks/useWorkspaceTopbar";
import { useWorkspaceView } from "@/lib/hooks/useWorkspaceQueries";
import { useScanEvents } from "@/lib/hooks/useScanEvents";
import type { Density, ReportProfile, ViewDTO, WidgetDTO } from "@/lib/types";
import type {
  DecisionItem,
  DecisionQueueDTO,
  EngineeringBriefDTO,
  RiskDeltaDTO,
} from "@/lib/dtos/batch-a";
import Card from "@/vds/primitives/Card";
import { setVenrukTier } from "@/lib/v1-api";

interface HomeWorkspacePanelProps {
  profile: ReportProfile;
  density: Density;
}

type NeedsItem = {
  id: string;
  severity: string;
  title: string;
  description?: string;
  actionLabel: string;
  href: string;
};

const QUICK_ACTIONS = [
  {
    id: "scan",
    label: "Run scan",
    subtitle: "Scan your codebase",
    href: null as string | null,
    className: "mission-control-action--scan",
  },
  {
    id: "queue",
    label: "Review queue",
    subtitle: "Take action on findings",
    href: "/engineering?mode=engineering",
    className: "mission-control-action--queue",
  },
  {
    id: "fix",
    label: "Approve fix",
    subtitle: "Review pending fixes",
    href: "/execution",
    className: "mission-control-action--fix",
  },
  {
    id: "ai",
    label: "Open Venruk AI",
    subtitle: "Ask anything",
    href: "/venruk-ai",
    className: "mission-control-action--ai",
  },
] as const;

const WORKSPACES = [
  {
    id: "engineering",
    label: "Engineering",
    href: "/engineering?mode=engineering",
    blurb: "Code health, quality and architecture",
  },
  {
    id: "execution",
    label: "Execution",
    href: "/execution",
    blurb: "Pipelines, deployments and operations",
  },
  {
    id: "knowledge",
    label: "Knowledge",
    href: "/knowledge",
    blurb: "Docs, runbooks and team knowledge",
  },
  {
    id: "organization",
    label: "Organization",
    href: "/organization",
    blurb: "Teams, roles and alignments",
  },
  {
    id: "settings",
    label: "Settings",
    href: "/settings",
    blurb: "Integrations, policies and admin",
  },
] as const;

const MODE_LINKS = [
  { id: "security", label: "Security", href: "/engineering?mode=security" },
  { id: "trends", label: "Trends", href: "/engineering?mode=trends" },
  { id: "compliance", label: "Compliance", href: "/engineering?mode=compliance" },
] as const;

function greetingForHour(hour: number): string {
  if (hour < 12) return "Good morning";
  if (hour < 18) return "Good afternoon";
  return "Good evening";
}

function displayName(subject: string): string {
  const base = subject.split("@")[0] ?? subject;
  const parts = base.split(/[._-]+/).filter(Boolean);
  if (!parts.length) return "there";
  return parts.map((part) => part.charAt(0).toUpperCase() + part.slice(1)).join(" ");
}

function widgetOfType<T>(view: ViewDTO | null | undefined, type: string): T | null {
  const match = view?.widgets?.find((widget: WidgetDTO) => {
    const id = String(widget.id ?? widget.widget_id ?? "");
    const widgetType = String(widget.type ?? widget.widget_type ?? "");
    return id === type || widgetType === type;
  });
  return (match as T | undefined) ?? null;
}

function severityTone(severity: string): string {
  const key = severity.toLowerCase();
  if (key.includes("critical") || key.includes("blocker")) return "critical";
  if (key.includes("high")) return "high";
  if (key.includes("medium") || key.includes("warn")) return "medium";
  return "low";
}

function relativeFromIso(iso: string | null | undefined): string {
  if (!iso) return "—";
  const then = Date.parse(iso);
  if (Number.isNaN(then)) return "—";
  const delta = Math.max(0, Date.now() - then);
  const mins = Math.floor(delta / 60_000);
  if (mins < 1) return "just now";
  if (mins < 60) return `${mins}m ago`;
  const hours = Math.floor(mins / 60);
  if (hours < 48) return `${hours}h ago`;
  return `${Math.floor(hours / 24)}d ago`;
}

function healthLabel(score: number | null): string {
  if (score == null) return "Score";
  if (score >= 80) return "Healthy";
  if (score >= 60) return "Watch";
  if (score >= 40) return "At risk";
  return "Critical";
}

/** Home — Mission Control (M001). Layout follows MOCK_REGISTRY layout_spec + normalization. */
export default function HomeWorkspacePanel({ profile, density }: HomeWorkspacePanelProps) {
  const auth = useWorkspaceAuth();
  const topbar = useWorkspaceTopbar(density);
  const scan = useScanEvents();
  const { data: view, isLoading, isError, refetch } = useWorkspaceView("engineering", density);
  const [showOnboardingCta, setShowOnboardingCta] = useState(false);
  const [hour, setHour] = useState(() => new Date().getHours());

  useEffect(() => {
    if (typeof window !== "undefined" && !window.localStorage.getItem("venruk.dogfood.tier")) {
      setVenrukTier("business", { dogfood: true });
    }
    setShowOnboardingCta(!isOnboardingCompleted());
    setHour(new Date().getHours());
  }, []);

  const brief = useMemo(
    () => widgetOfType<EngineeringBriefDTO & WidgetDTO>(view, "engineering-brief"),
    [view],
  );
  const queue = useMemo(
    () => widgetOfType<DecisionQueueDTO & WidgetDTO>(view, "decision-queue"),
    [view],
  );
  const risk = useMemo(
    () => widgetOfType<RiskDeltaDTO & WidgetDTO>(view, "risk-delta"),
    [view],
  );

  const needsItems = useMemo<NeedsItem[]>(() => {
    const fromDecisions =
      queue?.decisions?.slice(0, 3).map((decision, index) => ({
        id: decision.decision_id || `decision-${index}`,
        severity: decision.severity ?? "medium",
        title: decision.title,
        description: decision.finding_id ? `Finding ${decision.finding_id}` : undefined,
        actionLabel: "View & fix",
        href: decision.finding_id
          ? `/findings/detail?id=${encodeURIComponent(decision.finding_id)}`
          : "/engineering?mode=engineering",
      })) ?? [];
    if (fromDecisions.length) {
      return fromDecisions;
    }
    return (queue?.items ?? []).slice(0, 3).map((item: DecisionItem, index) => ({
      id: `item-${index}`,
      severity: item.severity ?? item.priority ?? "medium",
      title: item.title,
      actionLabel: "Open",
      href: "/engineering?mode=engineering",
    }));
  }, [queue]);

  const healthScoreRaw = brief?.health_score ?? brief?.metrics_top?.health_score ?? null;
  const healthScore = healthScoreRaw != null ? Math.round(Number(healthScoreRaw)) : null;
  const healthGrade = brief?.health_grade ?? brief?.metrics_top?.health_grade ?? "—";
  const healthDelta =
    brief?.metrics_top?.health_delta_label ??
    (risk ? `${risk.introduced >= 0 ? "+" : ""}${risk.introduced} vs last scan` : "vs last scan");
  const name = displayName(auth.subject);
  const greeting = `${greetingForHour(hour)}, ${name}`;
  const queueCount = queue?.count ?? queue?.items?.length ?? queue?.decisions?.length ?? 0;
  const scanning = scan.status === "running" || topbar.isScanning;
  const ringPct = healthScore == null ? 0 : Math.max(0, Math.min(100, healthScore));

  const activity = [
    {
      id: "scan",
      label: topbar.lastScanAt ? "Scan completed" : "No scans yet",
      meta: topbar.lastScanAt
        ? `Engine · ${relativeFromIso(topbar.lastScanAt)}`
        : "Run your first scan",
    },
    {
      id: "risk",
      label:
        risk != null
          ? `${risk.introduced} introduced · ${risk.regressed} regressed`
          : "Risk delta pending",
      meta: "vs last scan",
    },
    {
      id: "fixes",
      label:
        queueCount > 0
          ? `${queueCount} decisions awaiting action`
          : "Queue is clear",
      meta: "Decision queue",
    },
  ];

  return (
    <div className="mission-control">
      {showOnboardingCta ? (
        <Card className="mission-control-onboarding glass-panel">
          <div className="mission-control-onboarding__row">
            <div>
              <strong>Complete Day-One setup</strong>
              <p className="text-muted">
                Connect a repo, run your first scan, and open the governed loop in about fifteen minutes.
              </p>
            </div>
            <Link href="/onboarding" className="vds-btn vds-btn--primary">
              Start onboarding
            </Link>
          </div>
        </Card>
      ) : null}

      <section className="mission-control-hero" aria-label="Mission control greeting">
        <div>
          <h2 className="mission-control-hero__title">{greeting}</h2>
          <p className="mission-control-hero__subtitle text-muted">
            Your engineering world at a glance.
          </p>
        </div>
        <span className="mission-control-hero__pulse" aria-hidden="true" title={`${topbar.repoSlug} · ${topbar.branch}`} />
      </section>

      <section className="mission-control-actions" aria-label="Quick actions">
        {QUICK_ACTIONS.map((action) => {
          const label =
            action.id === "queue"
              ? `${action.label} (${queueCount})`
              : action.id === "fix"
                ? `${action.label}${queueCount ? ` (${queueCount})` : ""}`
                : scanning && action.id === "scan"
                  ? "Scanning…"
                  : action.label;

          if (action.id === "scan") {
            return (
              <button
                key={action.id}
                type="button"
                className={`mission-control-action ${action.className}`}
                disabled={scanning}
                onClick={() => void topbar.runScan()}
              >
                <span className="mission-control-action__label">{label}</span>
                <span className="mission-control-action__subtitle">{action.subtitle}</span>
              </button>
            );
          }

          return (
            <Link
              key={action.id}
              href={action.href!}
              className={`mission-control-action ${action.className}`}
            >
              <span className="mission-control-action__label">{label}</span>
              <span className="mission-control-action__subtitle">{action.subtitle}</span>
            </Link>
          );
        })}
      </section>

      {isLoading ? (
        <div className="mission-control-grid" aria-busy="true">
          <div className="mission-control-card glass-panel mission-control-card--skeleton" />
          <div className="mission-control-card glass-panel mission-control-card--skeleton" />
        </div>
      ) : null}

      {isError ? (
        <Card className="glass-panel">
          <p className="text-muted" style={{ margin: 0 }}>
            Mission control data failed to load.
          </p>
          <button
            type="button"
            className="vds-btn vds-btn--primary"
            style={{ marginTop: "0.75rem" }}
            onClick={() => void refetch()}
          >
            Retry
          </button>
        </Card>
      ) : null}

      {!isLoading && !isError ? (
        <section className="mission-control-grid" aria-label="Priorities and fleet">
          <article className="mission-control-card glass-panel">
            <header className="mission-control-card__head">
              <h3>What needs you</h3>
              <span className="text-muted">Top priorities, ranked by impact</span>
            </header>
            {needsItems.length === 0 ? (
              <p className="text-muted" style={{ margin: 0 }}>
                All clear. Nothing needs you right now — next scan runs on your schedule.
              </p>
            ) : (
              <ul className="mission-control-needs">
                {needsItems.map((item) => (
                  <li
                    key={item.id}
                    className={`mission-control-needs__item mission-control-needs__item--${severityTone(item.severity)}`}
                  >
                    <div>
                      <span className="mission-control-needs__sev">{item.severity}</span>
                      <p>{item.title}</p>
                      {item.description ? (
                        <span className="mission-control-needs__path text-muted">{item.description}</span>
                      ) : null}
                    </div>
                    <Link href={item.href} className="mission-control-needs__cta">
                      {item.actionLabel} →
                    </Link>
                  </li>
                ))}
              </ul>
            )}
            <Link href="/engineering?mode=engineering" className="mission-control-card__footer">
              View all in Review Queue →
            </Link>
          </article>

          <article className="mission-control-card glass-panel">
            <header className="mission-control-card__head">
              <h3>Fleet health</h3>
              <span className="text-muted">Real-time overview</span>
            </header>
            <div className="mission-control-fleet">
              <div
                className="mission-control-fleet__gauge"
                style={{ ["--ring-pct" as string]: `${ringPct}` }}
                aria-label={`Health score ${healthScore ?? healthGrade}`}
              >
                <strong>{healthScore != null ? healthScore : healthGrade}</strong>
                <span>{healthLabel(healthScore)}</span>
                <em className="mission-control-fleet__delta">{healthDelta}</em>
              </div>
              <div className="mission-control-fleet__stream">
                <p className="widget-label">Activity stream</p>
                <ul>
                  {activity.map((row) => (
                    <li key={row.id}>
                      <div>
                        <strong>{row.label}</strong>
                        <span className="text-muted">{row.meta}</span>
                      </div>
                    </li>
                  ))}
                </ul>
                <Link href="/notifications" className="mission-control-card__footer">
                  View all activity →
                </Link>
              </div>
            </div>
          </article>
        </section>
      ) : null}

      <section className="mission-control-workspaces" aria-label="Your workspaces">
        <header className="mission-control-card__head">
          <h3>Your workspaces</h3>
          <span className="text-muted">Jump into what matters.</span>
        </header>
        <div className="mission-control-workspaces__grid">
          {WORKSPACES.map((workspace) => (
            <Link
              key={workspace.id}
              href={workspace.href}
              className="mission-control-workspace glass-panel"
            >
              <strong>{workspace.label}</strong>
              <span className="text-muted">{workspace.blurb}</span>
            </Link>
          ))}
        </div>
        <div className="mission-control-mode-links" aria-label="Quick mode links">
          {MODE_LINKS.map((mode) => (
            <Link key={mode.id} href={mode.href} className="mission-control-mode-link">
              {mode.label}
            </Link>
          ))}
        </div>
      </section>
    </div>
  );
}
