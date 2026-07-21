"use client";

import Link from "next/link";
import React, { useMemo } from "react";

import {
  useKnowledgeWorkspace,
  type KnowledgeBlueprintSummary,
} from "@/lib/hooks/useKnowledgeWorkspace";
import { buildBlueprintDetailUrl, buildPassportUrl } from "@/lib/knowledge-detail-url";
import Badge from "@/vds/primitives/Badge";
import Button from "@/vds/primitives/Button";
import EmptyState from "@/vds/primitives/EmptyState";
import ErrorState from "@/vds/primitives/ErrorState";
import Skeleton from "@/vds/primitives/Skeleton";
import WidgetFrame from "@/vds/primitives/WidgetFrame";

const BLUEPRINT_KINDS = ["architecture", "security", "dependency", "deployment", "migration"] as const;

function blueprintTitle(blueprint: KnowledgeBlueprintSummary): string {
  if (blueprint.title?.trim()) {
    return blueprint.title;
  }
  return `${blueprint.kind} blueprint`;
}

/** M009 — Knowledge workspace home. BFF: GET /v1/api/workspace/knowledge */
export default function KnowledgeWorkspacePanel() {
  const { data, isLoading, isError, error, refetch, onboard, generateBlueprint, syncDocs } =
    useKnowledgeWorkspace();

  const completeness = data?.passport_completeness_pct ?? 0;
  const blueprints = data?.blueprints ?? [];
  const coverage = data?.coverage ?? {};

  const heroSubtitle = useMemo(() => {
    if (!data?.enabled) {
      return "Knowledge publishing is disabled for this tenant.";
    }
    const covered = coverage.types_covered ?? 0;
    const expected = coverage.types_expected ?? 0;
    return `${data.object_count} objects · ${covered}/${expected} types · ${blueprints.length} blueprints`;
  }, [blueprints.length, coverage.types_covered, coverage.types_expected, data]);

  if (isLoading) {
    return (
      <div style={{ display: "grid", gap: "var(--space-2)" }}>
        <Skeleton lines={2} />
        <Skeleton lines={6} />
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
  const healthScore = passport?.health?.score;

  return (
    <div style={{ display: "grid", gap: "var(--space-3)" }}>
      <header>
        <h2 className="text-xl font-bold" style={{ margin: 0 }}>
          Knowledge
        </h2>
        <p className="text-muted" style={{ marginTop: "var(--space-1)" }}>
          Engineering passport, blueprint gallery, and publish actions for stakeholders.
        </p>
      </header>

      <WidgetFrame
        title="Passport completeness"
        subtitle={heroSubtitle}
        className="executive-paper-card"
      >
        <div style={{ display: "flex", flexWrap: "wrap", gap: "1.5rem", alignItems: "center" }}>
          <div
            aria-label={`Passport ${Math.round(completeness)} percent complete`}
            style={{
              width: "96px",
              height: "96px",
              borderRadius: "50%",
              border: "6px solid var(--primary-default)",
              display: "grid",
              placeItems: "center",
              fontSize: "1.25rem",
              fontWeight: 700,
            }}
          >
            {Math.round(completeness)}%
          </div>
          <div style={{ display: "grid", gap: "0.35rem" }}>
            <strong>{passport?.repo_id ?? "Repository passport"}</strong>
            {healthScore != null ? (
              <span>
                Health score <strong>{String(healthScore)}</strong>
              </span>
            ) : null}
            {passport?.generated_at ? (
              <span className="text-muted">Updated {passport.generated_at}</span>
            ) : null}
            {coverage.program_ready ? (
              <Badge tone="primary">Program ready</Badge>
            ) : (
              <Badge tone="neutral">Building coverage</Badge>
            )}
          </div>
          <div style={{ marginLeft: "auto", display: "flex", flexWrap: "wrap", gap: "0.5rem" }}>
            <Link href={buildPassportUrl()} className="vds-btn vds-btn--secondary vds-btn--sm">
              View passport
            </Link>
            <Button variant="secondary" size="sm" onClick={() => void onboard.mutateAsync()}>
              Run onboard
            </Button>
            <Button variant="ghost" size="sm" onClick={() => void syncDocs.mutateAsync()}>
              Sync docs
            </Button>
            <Link href="/organization/reports" className="vds-btn vds-btn--ghost vds-btn--sm">
              Reports
            </Link>
          </div>
        </div>
      </WidgetFrame>

      <div
        style={{
          display: "grid",
          gap: "var(--space-3)",
          gridTemplateColumns: "minmax(0, 1.4fr) minmax(280px, 1fr)",
        }}
      >
        <WidgetFrame title="Blueprint gallery" subtitle={`${blueprints.length} published`}>
          {blueprints.length === 0 ? (
            <EmptyState
              title="No blueprints yet"
              description="Generate an architecture blueprint or run onboard to seed the gallery."
            />
          ) : (
            <div
              style={{
                display: "grid",
                gap: "var(--space-2)",
                gridTemplateColumns: "repeat(auto-fill, minmax(220px, 1fr))",
              }}
            >
              {blueprints.map((blueprint) => (
                <Link
                  key={blueprint.blueprint_id}
                  href={buildBlueprintDetailUrl(blueprint.blueprint_id)}
                  className="glass-panel"
                  style={{
                    padding: "var(--space-2)",
                    textDecoration: "none",
                    color: "inherit",
                    display: "block",
                  }}
                >
                  <Badge tone="neutral">{blueprint.kind}</Badge>
                  <h3 style={{ margin: "0.5rem 0 0.25rem", fontSize: "1rem" }}>{blueprintTitle(blueprint)}</h3>
                  <p className="text-xs text-muted" style={{ margin: 0 }}>
                    {blueprint.generated_at ? blueprint.generated_at : blueprint.blueprint_id}
                  </p>
                </Link>
              ))}
            </div>
          )}

          <div style={{ display: "flex", flexWrap: "wrap", gap: "0.5rem", marginTop: "var(--space-2)" }}>
            {BLUEPRINT_KINDS.map((kind) => (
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
        </WidgetFrame>

        <WidgetFrame title="Passport snapshot" subtitle="Identity + health from latest scan">
          {passport ? (
            <div style={{ display: "grid", gap: "0.65rem" }}>
              <Link href={buildPassportUrl()} className="vds-btn vds-btn--ghost vds-btn--sm" style={{ width: "fit-content" }}>
                Open full passport
              </Link>
              {passport.stack && passport.stack.length > 0 ? (
                <div>
                  <span className="text-xs text-muted">Stack</span>
                  <div style={{ display: "flex", flexWrap: "wrap", gap: "0.35rem", marginTop: "0.35rem" }}>
                    {passport.stack.slice(0, 6).map((item) => (
                      <Badge key={item} tone="neutral">
                        {item}
                      </Badge>
                    ))}
                  </div>
                </div>
              ) : null}
              <div>
                <span className="text-xs text-muted">Freshness</span>
                <p style={{ margin: "0.25rem 0 0" }}>
                  {coverage.freshness_pct != null ? `${coverage.freshness_pct}%` : "—"}
                </p>
              </div>
              <div>
                <span className="text-xs text-muted">Reports</span>
                <p style={{ margin: "0.25rem 0 0" }}>{coverage.report_count ?? 0} generated</p>
              </div>
              {data.recent_objects.length > 0 ? (
                <div>
                  <span className="text-xs text-muted">Recent objects</span>
                  <ul style={{ margin: "0.35rem 0 0", paddingLeft: "1.1rem" }}>
                    {data.recent_objects.slice(0, 5).map((obj) => (
                      <li key={obj.object_id} className="text-sm">
                        {obj.type}: {obj.title ?? obj.object_id}
                      </li>
                    ))}
                  </ul>
                </div>
              ) : null}
            </div>
          ) : (
            <EmptyState title="No passport" description="Run onboard to assemble the engineering passport." />
          )}
        </WidgetFrame>
      </div>
    </div>
  );
}
