"use client";

import Link from "next/link";
import React from "react";

import { useKnowledgePassportQuery } from "@/lib/hooks/useKnowledgePassportQuery";
import { useKnowledgePublish } from "@/lib/hooks/useKnowledgePublish";
import { useAccountEntitlements } from "@/lib/hooks/useAccountEntitlements";
import { UPGRADE_CTA } from "@/lib/entitlements";
import Badge from "@/vds/primitives/Badge";
import Button from "@/vds/primitives/Button";
import Card from "@/vds/primitives/Card";
import EmptyState from "@/vds/primitives/EmptyState";
import ErrorState from "@/vds/primitives/ErrorState";
import Skeleton from "@/vds/primitives/Skeleton";
import { useToast } from "@/vds/primitives/Toast";

function KeyValueGrid({ data }: { data: Record<string, unknown> }) {
  const entries = Object.entries(data).filter(([, value]) => value != null && value !== "");
  if (entries.length === 0) {
    return null;
  }
  return (
    <dl
      style={{
        margin: 0,
        display: "grid",
        gap: "0.5rem",
        gridTemplateColumns: "minmax(8rem, 0.35fr) minmax(0, 1fr)",
      }}
    >
      {entries.map(([key, value]) => (
        <React.Fragment key={key}>
          <dt className="text-xs text-muted" style={{ margin: 0 }}>
            {key.replace(/_/g, " ")}
          </dt>
          <dd style={{ margin: 0 }}>
            {typeof value === "object" ? JSON.stringify(value) : String(value)}
          </dd>
        </React.Fragment>
      ))}
    </dl>
  );
}

/** M028 — Passport viewer at `/knowledge/passport` with publish/share. */
export default function PassportViewerPanel() {
  const query = useKnowledgePassportQuery(false);
  const publish = useKnowledgePublish();
  const account = useAccountEntitlements();
  const { pushToast } = useToast();

  if (query.isLoading) {
    return (
      <div style={{ display: "grid", gap: "var(--space-2)" }}>
        <Skeleton lines={2} />
        <Skeleton lines={8} />
      </div>
    );
  }

  if (query.isError) {
    return (
      <ErrorState
        title="Passport unavailable"
        message={query.error instanceof Error ? query.error.message : "Failed to load passport"}
        onRetry={() => void query.refetch()}
      />
    );
  }

  const passport = query.data?.passport;
  if (!passport) {
    return (
      <EmptyState
        title="No passport"
        description="Run onboard from the Knowledge library to assemble the engineering passport."
      />
    );
  }

  const repoId = String(passport.repo_id ?? "repository");
  const identity = (passport.identity ?? {}) as Record<string, unknown>;
  const health = (passport.health ?? {}) as Record<string, unknown>;
  const risk = (passport.risk ?? {}) as Record<string, unknown>;
  const stack = Array.isArray(passport.stack) ? passport.stack.map(String) : [];
  const capabilities = Array.isArray(passport.capabilities) ? passport.capabilities : [];
  const timeline = Array.isArray(passport.timeline) ? passport.timeline : [];

  const handlePublish = () => {
    if (!account.entitlements.knowledge_publishing) {
      pushToast({ title: UPGRADE_CTA, description: "Publishing requires Pro.", tone: "neutral" });
      return;
    }
    void publish
      .mutateAsync({
        artifactKind: "passport",
        artifactId: repoId,
        targets: ["markdown", "html"],
      })
      .then((result) => {
        const manifestId = String(result.manifest?.manifest_id ?? result.manifest?.artifact_id ?? repoId);
        void account.touchFeature("knowledge_publishing");
        pushToast({
          title: "Passport published",
          description: `Manifest ${manifestId} exported to markdown and HTML.`,
          tone: "success",
        });
      })
      .catch(() => {
        pushToast({ title: "Publish failed", description: "Could not publish passport.", tone: "danger" });
      });
  };

  const handleCopyLink = () => {
    const url = new URL("/knowledge/passport", window.location.origin);
    void navigator.clipboard?.writeText(url.toString());
    pushToast({ title: "Link copied", description: "Passport share URL copied to clipboard." });
  };

  return (
    <div style={{ maxWidth: "52rem", display: "grid", gap: "var(--space-3)" }}>
      <nav className="text-muted" style={{ fontSize: "0.8125rem" }}>
        <Link href="/knowledge">Knowledge</Link>
        <span aria-hidden="true"> / </span>
        <span>Passport</span>
      </nav>

      <header style={{ display: "flex", flexWrap: "wrap", gap: "var(--space-2)", alignItems: "flex-start" }}>
        <div style={{ flex: "1 1 16rem" }}>
          <h2 className="text-xl font-bold" style={{ margin: 0 }}>
            Engineering passport
          </h2>
          <p className="text-muted text-sm" style={{ margin: "0.35rem 0 0" }}>
            {repoId}
            {passport.generated_at ? ` · Updated ${String(passport.generated_at)}` : null}
          </p>
        </div>
        <div style={{ display: "flex", flexWrap: "wrap", gap: "0.5rem" }}>
          <Button variant="secondary" size="sm" onClick={handlePublish} disabled={publish.isPending}>
            {publish.isPending ? "Publishing…" : "Publish / share"}
          </Button>
          <Button variant="ghost" size="sm" onClick={handleCopyLink}>
            Copy link
          </Button>
          <Link href="/knowledge" className="vds-btn vds-btn--ghost vds-btn--sm">
            Back to library
          </Link>
        </div>
      </header>

      <Card>
        <div style={{ padding: "var(--space-3)" }}>
          <h3 style={{ margin: "0 0 0.75rem" }}>Identity</h3>
          <KeyValueGrid data={identity} />
        </div>
      </Card>

      {stack.length > 0 ? (
        <Card>
          <div style={{ padding: "var(--space-3)" }}>
            <h3 style={{ margin: "0 0 0.75rem" }}>Stack</h3>
            <div style={{ display: "flex", flexWrap: "wrap", gap: "0.35rem" }}>
              {stack.map((item) => (
                <Badge key={item} tone="neutral">
                  {item}
                </Badge>
              ))}
            </div>
          </div>
        </Card>
      ) : null}

      {(health.score != null || Object.keys(health).length > 0) && (
        <Card>
          <div style={{ padding: "var(--space-3)" }}>
            <h3 style={{ margin: "0 0 0.75rem" }}>Health</h3>
            <KeyValueGrid data={health} />
          </div>
        </Card>
      )}

      {Object.keys(risk).length > 0 ? (
        <Card>
          <div style={{ padding: "var(--space-3)" }}>
            <h3 style={{ margin: "0 0 0.75rem" }}>Risk</h3>
            <KeyValueGrid data={risk} />
          </div>
        </Card>
      ) : null}

      {capabilities.length > 0 ? (
        <Card>
          <div style={{ padding: "var(--space-3)" }}>
            <h3 style={{ margin: "0 0 0.75rem" }}>Capabilities</h3>
            <ul style={{ margin: 0, paddingLeft: "1.1rem" }}>
              {capabilities.slice(0, 12).map((cap, index) => {
                const item = cap as Record<string, unknown>;
                const label = String(item.name ?? item.id ?? item.title ?? `Capability ${index + 1}`);
                return (
                  <li key={`${label}-${index}`} className="text-sm">
                    {label}
                  </li>
                );
              })}
            </ul>
          </div>
        </Card>
      ) : null}

      {timeline.length > 0 ? (
        <Card>
          <div style={{ padding: "var(--space-3)" }}>
            <h3 style={{ margin: "0 0 0.75rem" }}>Timeline</h3>
            <ul style={{ margin: 0, paddingLeft: "1.1rem" }}>
              {timeline.slice(0, 8).map((entry, index) => {
                const item = entry as Record<string, unknown>;
                const label = String(item.event ?? item.label ?? item.title ?? `Event ${index + 1}`);
                const when = item.at ?? item.timestamp;
                return (
                  <li key={`${label}-${index}`} className="text-sm">
                    {when ? `${String(when)} — ` : ""}
                    {label}
                  </li>
                );
              })}
            </ul>
          </div>
        </Card>
      ) : null}
    </div>
  );
}
