"use client";

import Link from "next/link";
import React, { useMemo, useState } from "react";

import KnowledgeGraphCanvas from "@/components/knowledge/KnowledgeGraphCanvas";
import {
  useKnowledgeWorkspace,
  type KnowledgeBlueprintSummary,
} from "@/lib/hooks/useKnowledgeWorkspace";
import { buildBlueprintDetailUrl, buildPassportUrl } from "@/lib/knowledge-detail-url";
import Badge from "@/vds/primitives/Badge";
import Button from "@/vds/primitives/Button";
import EmptyState from "@/vds/primitives/EmptyState";
import ErrorState from "@/vds/primitives/ErrorState";
import ProgressRing from "@/vds/primitives/ProgressRing";
import Skeleton from "@/vds/primitives/Skeleton";

const BLUEPRINT_KINDS = ["architecture", "security", "dependency", "deployment", "migration"] as const;

function blueprintTitle(blueprint: KnowledgeBlueprintSummary): string {
  if (blueprint.title?.trim()) {
    return blueprint.title;
  }
  return `${blueprint.kind} blueprint`;
}

function relativeLabel(iso?: string): string {
  if (!iso) return "—";
  const ts = Date.parse(iso);
  if (Number.isNaN(ts)) return iso;
  const mins = Math.max(0, Math.floor((Date.now() - ts) / 60_000));
  if (mins < 60) return `${Math.max(1, mins)}m ago`;
  const hours = Math.floor(mins / 60);
  if (hours < 48) return `${hours}h ago`;
  return `${Math.floor(hours / 24)}d ago`;
}

/** M009 — Knowledge workspace: passport · graph · blueprints (mock layout_spec). */
export default function KnowledgeWorkspacePanel() {
  const { data, isLoading, isError, error, refetch, onboard, generateBlueprint, syncDocs } =
    useKnowledgeWorkspace();
  const [graphQuery, setGraphQuery] = useState("");

  const completeness = data?.passport_completeness_pct ?? 0;
  const blueprints = data?.blueprints ?? [];
  const coverage = data?.coverage ?? {};

  const trustScore = useMemo(() => {
    const health = data?.passport?.health?.score;
    if (typeof health === "number") return Math.round(health);
    return Math.round(completeness);
  }, [completeness, data?.passport?.health?.score]);

  if (isLoading) {
    return (
      <div style={{ display: "grid", gap: "var(--space-2)" }}>
        <Skeleton lines={2} />
        <Skeleton lines={8} />
      </div>
    );
  }

  if (isError) {
    return (
      <ErrorState
        title="Knowledge workspace unavailable"
        message={error instanceof Error ? error.message : "Failed to load knowledge home"}
        onRetry={() => void refetch()}
      />
    );
  }

  if (!data?.enabled) {
    return (
      <EmptyState
        title="Knowledge publishing disabled"
        description="Enable product.knowledge to use passport, blueprints, and publish flows."
      />
    );
  }

  const passport = data.passport;
  const languages = (passport?.stack ?? []).slice(0, 4);
  const filteredBlueprints = blueprints.filter((bp) => {
    const q = graphQuery.trim().toLowerCase();
    if (!q) return true;
    return blueprintTitle(bp).toLowerCase().includes(q) || bp.kind.toLowerCase().includes(q);
  });

  return (
    <div className="knowledge-workspace mock-fidelity-enter">
      <header className="knowledge-workspace__header">
        <div>
          <h2 className="text-xl font-bold" style={{ margin: 0 }}>
            Knowledge
          </h2>
          <p className="text-muted" style={{ marginTop: "var(--space-1)" }}>
            Engineering graph · Repository passport · Published findings
          </p>
        </div>
        <label className="knowledge-workspace__search">
          <span className="sr-only">Search knowledge graph</span>
          <input
            value={graphQuery}
            onChange={(event) => setGraphQuery(event.target.value)}
            placeholder="Search knowledge graph…"
          />
        </label>
      </header>

      <div className="knowledge-workspace__grid">
        <article className="knowledge-passport glass-panel">
          <header className="knowledge-panel-head">
            <h3>Repository Passport</h3>
            <Badge tone={coverage.program_ready ? "primary" : "neutral"}>
              {coverage.program_ready ? "Active" : "Building"}
            </Badge>
          </header>

          <div className="knowledge-passport__identity">
            <div className="knowledge-passport__mark" aria-hidden="true" />
            <div>
              <strong>{passport?.repo_id ?? "Engineering repository"}</strong>
              <p className="text-muted text-sm" style={{ margin: 0 }}>
                Engineering repository
              </p>
            </div>
          </div>

          <div className="knowledge-passport__helix" aria-hidden="true">
            <span />
            <span />
            <span />
          </div>

          <div className="knowledge-passport__langs">
            <p className="widget-label">Languages</p>
            {languages.length ? (
              languages.map((lang, index) => {
                const pct = Math.max(18, 78 - index * 14);
                return (
                  <div key={lang} className="knowledge-passport__lang">
                    <span>{lang}</span>
                    <span className="knowledge-passport__lang-track">
                      <i style={{ width: `${pct}%` }} />
                    </span>
                    <em>{pct}%</em>
                  </div>
                );
              })
            ) : (
              <p className="text-muted text-sm">Languages appear after passport publish.</p>
            )}
          </div>

          <div className="knowledge-passport__trust">
            <ProgressRing
              value={trustScore}
              size={88}
              stroke={9}
              tone={trustScore >= 80 ? "success" : trustScore >= 60 ? "primary" : "warning"}
              label={`${trustScore}`}
              sublabel="/ 100"
            />
            <div>
              <strong>{trustScore >= 80 ? "High trust · Verified" : "Trust forming"}</strong>
              <p className="text-muted text-sm" style={{ margin: 0 }}>
                Last published {relativeLabel(passport?.generated_at)}
              </p>
              <div style={{ display: "flex", gap: "0.4rem", flexWrap: "wrap", marginTop: "0.5rem" }}>
                <Link href={buildPassportUrl()} className="vds-btn vds-btn--secondary vds-btn--sm">
                  View passport
                </Link>
                <Button variant="ghost" size="sm" onClick={() => void onboard.mutateAsync()}>
                  Publish
                </Button>
              </div>
            </div>
          </div>
        </article>

        <article className="knowledge-graph-panel glass-panel">
          <header className="knowledge-panel-head">
            <h3>Knowledge graph</h3>
            <Button variant="ghost" size="sm" onClick={() => void syncDocs.mutateAsync()}>
              Sync
            </Button>
          </header>
          <KnowledgeGraphCanvas
            objectCount={data.object_count}
            recentObjects={data.recent_objects}
            reportsApprox={coverage.report_count}
          />
        </article>

        <article className="knowledge-blueprints glass-panel">
          <header className="knowledge-panel-head">
            <h3>Blueprint gallery</h3>
            <span className="text-muted text-sm">{blueprints.length}</span>
          </header>

          {filteredBlueprints.length === 0 ? (
            <EmptyState
              title="No blueprints yet"
              description="Blueprints are generated documents — architecture guides, onboarding docs, debt reports."
            />
          ) : (
            <ul className="knowledge-blueprints__list">
              {filteredBlueprints.slice(0, 5).map((blueprint) => (
                <li key={blueprint.blueprint_id} className="knowledge-blueprints__item">
                  <div className="knowledge-blueprints__thumb" data-kind={blueprint.kind} aria-hidden="true" />
                  <div>
                    <strong>{blueprintTitle(blueprint)}</strong>
                    <p className="text-muted text-sm" style={{ margin: "0.15rem 0" }}>
                      v{blueprint.version ?? 1} · Updated {relativeLabel(blueprint.generated_at)}
                    </p>
                    <p className="text-sm" style={{ margin: 0 }}>
                      {blueprint.kind} blueprint for stakeholders and onboarding.
                    </p>
                    <div className="knowledge-blueprints__actions">
                      <Link href={buildBlueprintDetailUrl(blueprint.blueprint_id)}>Open</Link>
                      <span>PDF</span>
                      <span>HTML</span>
                    </div>
                  </div>
                </li>
              ))}
            </ul>
          )}

          <div className="knowledge-blueprints__generate">
            {BLUEPRINT_KINDS.slice(0, 3).map((kind) => (
              <Button
                key={kind}
                variant="secondary"
                size="sm"
                onClick={() => void generateBlueprint.mutateAsync(kind)}
              >
                Generate {kind}
              </Button>
            ))}
          </div>
          <Link href="/knowledge" className="mission-control-card__footer">
            View all blueprints →
          </Link>
        </article>
      </div>
    </div>
  );
}
