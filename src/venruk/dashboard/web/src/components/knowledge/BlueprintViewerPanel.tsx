"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import React, { useMemo } from "react";

import { useKnowledgeBlueprintQuery } from "@/lib/hooks/useKnowledgeBlueprintQuery";
import { useKnowledgePublish } from "@/lib/hooks/useKnowledgePublish";
import { useAccountEntitlements } from "@/lib/hooks/useAccountEntitlements";
import { parseBlueprintDetailId } from "@/lib/knowledge-detail-url";
import { UPGRADE_CTA } from "@/lib/entitlements";
import Badge from "@/vds/primitives/Badge";
import Button from "@/vds/primitives/Button";
import Card from "@/vds/primitives/Card";
import EmptyState from "@/vds/primitives/EmptyState";
import { useToast } from "@/vds/primitives/Toast";

function renderSectionBody(body: unknown): React.ReactNode {
  if (body == null) {
    return null;
  }
  if (typeof body === "string") {
    return <p style={{ margin: 0 }}>{body}</p>;
  }
  if (typeof body !== "object") {
    return <p style={{ margin: 0 }}>{String(body)}</p>;
  }
  const record = body as Record<string, unknown>;
  const summary = record.summary ?? record.description ?? record.text;
  if (typeof summary === "string" && summary.trim()) {
    return <p style={{ margin: 0 }}>{summary}</p>;
  }
  return (
    <pre
      className="text-xs"
      style={{
        margin: 0,
        padding: "var(--space-2)",
        borderRadius: "var(--radius-sm)",
        background: "var(--surface-muted)",
        overflow: "auto",
      }}
    >
      {JSON.stringify(body, null, 2)}
    </pre>
  );
}

/** M027 — Blueprint viewer at `/knowledge/blueprint/detail?id=` (static-export stand-in for `/knowledge/blueprints/:id`). */
export default function BlueprintViewerPanel() {
  const searchParams = useSearchParams();
  const blueprintId = useMemo(() => parseBlueprintDetailId(searchParams), [searchParams]);
  const query = useKnowledgeBlueprintQuery(blueprintId);
  const publish = useKnowledgePublish();
  const account = useAccountEntitlements();
  const { pushToast } = useToast();

  if (!blueprintId) {
    return (
      <EmptyState
        title="Blueprint not specified"
        description="Open a blueprint from the Knowledge library or append ?id=BLUEPRINT_ID to this URL."
      />
    );
  }

  if (query.isLoading) {
    return (
      <Card>
        <p className="text-muted" style={{ margin: 0, padding: "var(--space-3)" }}>
          Loading blueprint…
        </p>
      </Card>
    );
  }

  if (query.isError || !query.data?.blueprint) {
    return (
      <EmptyState
        title="Blueprint not found"
        description={`No blueprint matches id "${blueprintId}". Generate one from the Knowledge library.`}
      />
    );
  }

  const blueprint = query.data.blueprint;
  const manifest = query.data.manifest ?? {};
  const sections = Array.isArray(blueprint.sections) ? blueprint.sections : [];
  const diagrams = Array.isArray(blueprint.diagrams) ? blueprint.diagrams : [];
  const title = String(blueprint.title ?? "Blueprint");
  const kind = String(blueprint.kind ?? "blueprint");

  const handlePublish = () => {
    if (!account.entitlements.knowledge_publishing) {
      pushToast({ title: UPGRADE_CTA, description: "Publishing requires Pro.", tone: "neutral" });
      return;
    }
    void publish
      .mutateAsync({
        artifactKind: "blueprint",
        artifactId: blueprintId,
        targets: ["markdown", "html"],
      })
      .then((result) => {
        const manifestId = String(result.manifest?.manifest_id ?? result.manifest?.artifact_id ?? blueprintId);
        void account.touchFeature("knowledge_publishing");
        pushToast({
          title: "Blueprint published",
          description: `Manifest ${manifestId} exported to markdown and HTML.`,
          tone: "success",
        });
      })
      .catch(() => {
        pushToast({ title: "Publish failed", description: "Could not publish blueprint.", tone: "danger" });
      });
  };

  return (
    <div style={{ maxWidth: "52rem", display: "grid", gap: "var(--space-3)" }}>
      <nav className="text-muted" style={{ fontSize: "0.8125rem" }}>
        <Link href="/knowledge">Knowledge</Link>
        <span aria-hidden="true"> / </span>
        <span>Blueprint</span>
      </nav>

      <header style={{ display: "flex", flexWrap: "wrap", gap: "var(--space-2)", alignItems: "flex-start" }}>
        <div style={{ flex: "1 1 16rem" }}>
          <Badge tone="neutral">{kind}</Badge>
          <h2 className="text-xl font-bold" style={{ margin: "0.35rem 0 0" }}>
            {title}
          </h2>
          <p className="text-muted text-sm" style={{ margin: "0.35rem 0 0" }}>
            {blueprintId}
            {blueprint.generated_at ? ` · ${String(blueprint.generated_at)}` : null}
          </p>
        </div>
        <div style={{ display: "flex", flexWrap: "wrap", gap: "0.5rem" }}>
          <Button variant="secondary" size="sm" onClick={handlePublish} disabled={publish.isPending}>
            {publish.isPending ? "Publishing…" : "Publish / share"}
          </Button>
          <Link href="/knowledge" className="vds-btn vds-btn--ghost vds-btn--sm">
            Back to library
          </Link>
        </div>
      </header>

      {manifest.content_hash ? (
        <Card>
          <div style={{ padding: "var(--space-3)" }}>
            <span className="text-xs text-muted">Content hash</span>
            <p className="text-sm" style={{ margin: "0.25rem 0 0", fontFamily: "monospace" }}>
              {String(manifest.content_hash)}
            </p>
          </div>
        </Card>
      ) : null}

      {diagrams.length > 0 ? (
        <Card>
          <div style={{ padding: "var(--space-3)", display: "grid", gap: "var(--space-2)" }}>
            <h3 style={{ margin: 0 }}>Diagrams</h3>
            {diagrams.map((diagram, index) => {
              const item = diagram as Record<string, unknown>;
              const diagramTitle = String(item.title ?? item.kind ?? `Diagram ${index + 1}`);
              const content = String(item.content ?? "");
              return (
                <div key={`${diagramTitle}-${index}`}>
                  <strong className="text-sm">{diagramTitle}</strong>
                  {item.kind ? <Badge tone="neutral">{String(item.kind)}</Badge> : null}
                  <pre
                    className="text-xs"
                    style={{
                      margin: "0.5rem 0 0",
                      padding: "var(--space-2)",
                      borderRadius: "var(--radius-sm)",
                      background: "var(--surface-muted)",
                      overflow: "auto",
                    }}
                  >
                    {content || "(empty diagram)"}
                  </pre>
                </div>
              );
            })}
          </div>
        </Card>
      ) : null}

      <div style={{ display: "grid", gap: "var(--space-2)" }}>
        {sections.length === 0 ? (
          <EmptyState title="No sections" description="This blueprint has no section content yet." />
        ) : (
          sections.map((section, index) => {
            const item = section as Record<string, unknown>;
            const sectionTitle = String(item.title ?? item.id ?? `Section ${index + 1}`);
            return (
              <Card key={String(item.id ?? index)}>
                <div style={{ padding: "var(--space-3)" }}>
                  <div style={{ display: "flex", flexWrap: "wrap", gap: "0.35rem", alignItems: "center" }}>
                    <h3 style={{ margin: 0, fontSize: "1rem" }}>{sectionTitle}</h3>
                    {item.object_type ? <Badge tone="neutral">{String(item.object_type)}</Badge> : null}
                  </div>
                  <div style={{ marginTop: "var(--space-2)" }}>{renderSectionBody(item.body)}</div>
                </div>
              </Card>
            );
          })
        )}
      </div>
    </div>
  );
}
