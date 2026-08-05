"use client";

import React, { useMemo, useState } from "react";

import type { KnowledgeObjectSummary } from "@/lib/hooks/useKnowledgeWorkspace";

interface KnowledgeGraphCanvasProps {
  objectCount: number;
  recentObjects: KnowledgeObjectSummary[];
  findingsApprox?: number;
  decisionsApprox?: number;
  scansApprox?: number;
  reportsApprox?: number;
}

type Cluster = {
  id: string;
  label: string;
  count: number;
  cx: number;
  cy: number;
  tone: string;
};

/** Illustrated knowledge graph (M009) — CSS/SVG nodes with hover card. */
export default function KnowledgeGraphCanvas({
  objectCount,
  recentObjects,
  findingsApprox,
  decisionsApprox,
  scansApprox,
  reportsApprox,
}: KnowledgeGraphCanvasProps) {
  const clusters = useMemo<Cluster[]>(() => {
    const findings = findingsApprox ?? Math.max(1, Math.round(objectCount * 0.4));
    const decisions = decisionsApprox ?? Math.max(1, Math.round(objectCount * 0.2));
    const scans = scansApprox ?? Math.max(1, Math.round(objectCount * 0.3));
    const reports = reportsApprox ?? Math.max(1, Math.round(objectCount * 0.1));
    return [
      { id: "findings", label: "Findings", count: findings, cx: 28, cy: 42, tone: "var(--primary-default, #5ac8fa)" },
      { id: "decisions", label: "Decisions", count: decisions, cx: 72, cy: 28, tone: "#a78bfa" },
      { id: "scans", label: "Scans", count: scans, cx: 55, cy: 68, tone: "var(--text-default, #f5f5f7)" },
      { id: "reports", label: "Reports", count: reports, cx: 78, cy: 72, tone: "var(--success, #30d158)" },
    ];
  }, [decisionsApprox, findingsApprox, objectCount, reportsApprox, scansApprox]);

  const focus = recentObjects[0];
  const [active, setActive] = useState<string | null>(focus ? "findings" : null);
  const [zoom, setZoom] = useState(1);

  if (objectCount <= 0 && recentObjects.length === 0) {
    return (
      <div className="knowledge-graph knowledge-graph--empty">
        <p className="text-muted" style={{ margin: 0, textAlign: "center", maxWidth: 320 }}>
          Your knowledge graph builds itself as scans run. Run a scan to add the first nodes.
        </p>
      </div>
    );
  }

  return (
    <div className="knowledge-graph">
      <div className="knowledge-graph__stage" style={{ transform: `scale(${zoom})` }}>
        <svg className="knowledge-graph__edges" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">
          <line x1="28" y1="42" x2="72" y2="28" />
          <line x1="28" y1="42" x2="55" y2="68" />
          <line x1="72" y1="28" x2="78" y2="72" />
          <line x1="55" y1="68" x2="78" y2="72" />
          <line x1="55" y1="68" x2="72" y2="28" />
        </svg>
        {clusters.map((cluster) => (
          <button
            key={cluster.id}
            type="button"
            className={`knowledge-graph__node${active === cluster.id ? " is-active" : ""}`}
            style={
              {
                left: `${cluster.cx}%`,
                top: `${cluster.cy}%`,
                ["--node-tone" as string]: cluster.tone,
              } as React.CSSProperties
            }
            onClick={() => setActive(cluster.id)}
          >
            <strong>{cluster.count}</strong>
            <span>{cluster.label}</span>
          </button>
        ))}

        {active ? (
          <div className="knowledge-graph__card glass-panel">
            <div className="knowledge-graph__card-head">
              <span className="knowledge-graph__pill">
                {focus?.type ?? active}
              </span>
              <strong>{focus?.title ?? focus?.object_id ?? clusters.find((c) => c.id === active)?.label}</strong>
            </div>
            <p className="text-muted text-sm">
              Graph cluster for {active}. Open details to inspect linked objects from recent scans.
            </p>
            <a href={focus ? `/findings/detail?id=${encodeURIComponent(focus.object_id)}` : "/engineering"} className="mission-control-card__footer">
              View details →
            </a>
          </div>
        ) : null}
      </div>

      <div className="knowledge-graph__footer">
        <div className="knowledge-graph__legend">
          {clusters.map((cluster) => (
            <span key={cluster.id} style={{ ["--node-tone" as string]: cluster.tone } as React.CSSProperties}>
              <i /> {cluster.label}
            </span>
          ))}
        </div>
        <div className="knowledge-graph__zoom">
          <button type="button" onClick={() => setZoom((z) => Math.max(0.8, z - 0.1))} aria-label="Zoom out">
            −
          </button>
          <button type="button" onClick={() => setZoom((z) => Math.min(1.4, z + 0.1))} aria-label="Zoom in">
            +
          </button>
        </div>
      </div>
    </div>
  );
}
