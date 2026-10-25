"use client";

import React, { useMemo, useState } from "react";

type GraphNode = {
  id: string;
  label?: string;
  findings?: number;
  max_severity?: string;
  instability?: number;
};

type GraphEdge = {
  source: string;
  target: string;
};

type Lens = {
  id: string;
  label: string;
  diagram?: {
    nodes?: GraphNode[];
    edges?: GraphEdge[];
    mermaid?: string;
    metadata?: Record<string, unknown>;
  };
};

type Props = {
  dto: Record<string, unknown>;
};

const LENS_LABELS: Record<string, string> = {
  architecture: "Structure",
  dependency: "Dependencies",
  security: "Security",
};

function layoutNodes(nodes: GraphNode[], width: number, height: number) {
  const radius = Math.min(width, height) * 0.34;
  const cx = width / 2;
  const cy = height / 2;
  return nodes.map((node, index) => {
    const angle = (2 * Math.PI * index) / Math.max(nodes.length, 1);
    return {
      ...node,
      x: cx + radius * Math.cos(angle),
      y: cy + radius * Math.sin(angle),
    };
  });
}

export default function DependencyGraphCanvas({ dto }: Props) {
  const lenses = (Array.isArray(dto.lenses) ? dto.lenses : []) as Lens[];
  const defaultLens = String(dto.active_lens ?? "dependency");
  const [activeLens, setActiveLens] = useState(defaultLens);
  const [focusedId, setFocusedId] = useState<string | null>(null);

  const active = useMemo(() => {
    const match = lenses.find((lens) => lens.id === activeLens);
    if (match?.diagram) {
      return match.diagram;
    }
    return {
      nodes: (Array.isArray(dto.nodes) ? dto.nodes : []) as GraphNode[],
      edges: (Array.isArray(dto.edges) ? dto.edges : []) as GraphEdge[],
      mermaid: String(dto.mermaid ?? ""),
      metadata: (dto.metadata ?? {}) as Record<string, unknown>,
    };
  }, [activeLens, dto.edges, dto.lenses, dto.metadata, dto.mermaid, dto.nodes, lenses]);

  const nodes = layoutNodes((active.nodes ?? []).slice(0, 18), 520, 280);
  const positions = Object.fromEntries(nodes.map((node) => [node.id, node]));
  const edges = (active.edges ?? []).filter(
    (edge) => positions[edge.source] && positions[edge.target],
  );

  const tabs = lenses.length
    ? lenses
    : Object.keys(LENS_LABELS).map((id) => ({ id, label: LENS_LABELS[id] }));

  return (
    <div className="dependency-graph-widget">
      <div className="dependency-graph-tabs" role="tablist" aria-label="Graph lenses">
        {tabs.map((lens) => (
          <button
            key={lens.id}
            type="button"
            role="tab"
            aria-selected={activeLens === lens.id}
            className={activeLens === lens.id ? "is-active" : undefined}
            onClick={() => {
              setActiveLens(lens.id);
              setFocusedId(null);
            }}
          >
            {lens.label}
          </button>
        ))}
      </div>
      <svg viewBox="0 0 520 280" className="dependency-graph-canvas" role="img" aria-label="Repository graph">
        {edges.map((edge) => {
          const from = positions[edge.source];
          const to = positions[edge.target];
          if (!from || !to) return null;
          const dimmed = focusedId !== null && focusedId !== edge.source && focusedId !== edge.target;
          return (
            <line
              key={`${edge.source}-${edge.target}`}
              x1={from.x}
              y1={from.y}
              x2={to.x}
              y2={to.y}
              className={dimmed ? "graph-edge is-dimmed" : "graph-edge"}
            />
          );
        })}
        {nodes.map((node) => {
          const dimmed = focusedId !== null && focusedId !== node.id;
          const label = node.label ?? node.id;
          return (
            <g
              key={node.id}
              className={dimmed ? "graph-node is-dimmed" : "graph-node"}
              onClick={() => setFocusedId((current) => (current === node.id ? null : node.id))}
            >
              <circle cx={node.x} cy={node.y} r={18} />
              <text x={node.x} y={node.y + 32} textAnchor="middle">
                {label.length > 14 ? `${label.slice(0, 12)}…` : label}
              </text>
            </g>
          );
        })}
      </svg>
      <div className="dependency-graph-meta text-xs text-muted">
        {Number(active.metadata?.edge_count ?? dto.edge_count ?? edges.length)} edges
        {typeof active.metadata?.cycle_count === "number" ? ` · ${active.metadata.cycle_count} cycles` : ""}
      </div>
    </div>
  );
}
