"use client";

import React, { memo, useEffect, useMemo, useState } from "react";
import { useRouter } from "next/navigation";
import { useQuery } from "@tanstack/react-query";

import type {
  BatchAWidgetProps,
  ComparativeDecision,
  DecisionItem,
  DecisionQueueDTO,
} from "@/lib/dtos/batch-a";
import {
  buildIdeUrl,
  getPreferredIde,
  IDE_OPTIONS,
  preferredIdeLabel,
  setPreferredIde,
  type PreferredIde,
} from "@/lib/ide-routing";
import { fetchWorkspaceMeta } from "@/lib/bff-fetch";
import {
  decisionItemToFindingDetail,
  decisionToFindingDetail,
  useFindingDetailOptional,
} from "@/lib/finding-detail-context";
import { postDecisionAction } from "@/lib/v1-api";
import { buildExecutionBridgeUrl } from "@/lib/execution-bridge";
import type { Density } from "@/lib/types";
import { useWorkspaceDensityOptional } from "@/lib/workspace-density-context";
import SeverityBadge from "@/vds/components/SeverityBadge";
import WidgetFrame from "@/vds/primitives/WidgetFrame";

import { displayEnum, displayTitle } from "./shared";

const SEV_RANK: Record<string, number> = {
  blocker: 0,
  critical: 1,
  high: 2,
  medium: 3,
  low: 4,
};

function sevRank(s: string | undefined): number {
  return SEV_RANK[String(s ?? "medium").toLowerCase()] ?? 3;
}

function riskScoreFromDecision(decision: ComparativeDecision): number {
  const impact = decision.options?.[0]?.impact ?? "";
  const match = impact.match(/[−-](\d+)\s*risk/i);
  return match ? Number(match[1]) : 0;
}

function sortDecisions(decisions: ComparativeDecision[]): ComparativeDecision[] {
  return [...decisions].sort((a, b) => {
    const rankDiff = sevRank(a.severity) - sevRank(b.severity);
    if (rankDiff !== 0) return rankDiff;
    return riskScoreFromDecision(b) - riskScoreFromDecision(a);
  });
}

function extractRuleId(decision: ComparativeDecision): string | null {
  if (decision.rule_id) {
    return decision.rule_id;
  }
  return extractDisplayId(decision.finding_id);
}

function OpenCodePanel({
  decision,
  projectRoot,
  githubRepoUrl,
  onClose,
}: {
  decision: ComparativeDecision;
  projectRoot?: string;
  githubRepoUrl?: string | null;
  onClose: () => void;
}) {
  const [preferred, setPreferred] = useState<PreferredIde | null>(() => getPreferredIde());
  const [remember, setRemember] = useState(true);
  const filePath = decision.file_path;
  const lineNumber = decision.line_number ?? 1;

  if (!filePath) {
    return (
      <p style={{ marginTop: "0.6rem", fontSize: "0.75rem", color: "var(--text-muted)" }}>
        Location unavailable for this finding.
        <button type="button" onClick={onClose} style={{ marginLeft: "0.5rem" }}>
          Close
        </button>
      </p>
    );
  }

  const absolutePath =
    filePath.startsWith("/") || !projectRoot ? filePath : `${projectRoot.replace(/\/$/, "")}/${filePath}`;

  const openIde = (ide: PreferredIde) => {
    if (remember) {
      setPreferredIde(ide);
      setPreferred(ide);
    }
    const url = buildIdeUrl(ide, {
      filePath: absolutePath,
      lineNumber,
      projectName: projectRoot?.split("/").pop(),
      githubRepoUrl: githubRepoUrl ?? undefined,
    });
    window.open(url, "_blank", "noopener,noreferrer");
  };

  if (!preferred) {
    return (
      <div style={{ marginTop: "0.65rem", paddingTop: "0.65rem", borderTop: "1px solid var(--border-default)" }}>
        <p style={{ fontSize: "0.75rem", color: "var(--text-muted)", marginBottom: "0.5rem" }}>
          Choose your IDE to open findings directly:
        </p>
        <div style={{ display: "flex", gap: "0.4rem", flexWrap: "wrap" }}>
          {IDE_OPTIONS.map((ide) => (
            <button key={ide} type="button" onClick={() => openIde(ide)} className="decision-action-btn">
              {preferredIdeLabel(ide)}
            </button>
          ))}
        </div>
        <label style={{ display: "flex", gap: "0.35rem", marginTop: "0.5rem", fontSize: "0.72rem" }}>
          <input type="checkbox" checked={remember} onChange={(e) => setRemember(e.target.checked)} />
          Remember this choice
        </label>
        <button type="button" onClick={onClose} style={{ marginTop: "0.5rem", fontSize: "0.72rem" }}>
          Cancel
        </button>
      </div>
    );
  }

  return (
    <div style={{ marginTop: "0.5rem" }}>
      <button type="button" onClick={() => openIde(preferred)} className="decision-action-btn">
        Open in {preferredIdeLabel(preferred)} ↗
      </button>
      <button type="button" onClick={onClose} style={{ marginLeft: "0.5rem", fontSize: "0.72rem" }}>
        Close
      </button>
    </div>
  );
}

function extractDisplayId(findingId: string | undefined): string | null {
  if (!findingId) return null;
  const m = findingId.match(/(CVE-\d{4}-\d+|GHSA-[a-z0-9-]+)/i);
  if (m) return m[1].toUpperCase();
  const stripped = findingId.replace(/^(DEP-CVE-|DEP-LIC-|CC-)/, "");
  return stripped.length > 30 ? stripped.slice(0, 30) : stripped;
}

const DEFER_OPTIONS = [
  "Next sprint",
  "Next release window",
  "This module is deprecated",
  "Accepted risk — team decision",
  "Custom date",
];

// ─── Fix command panel ──────────────────────────────────────────────────────

function FixCommandPanel({ command }: { command: string }) {
  const [copied, setCopied] = useState(false);
  const copy = () => {
    void navigator.clipboard?.writeText(command);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };
  return (
    <div
      style={{
        marginTop: "0.6rem",
        padding: "0.55rem 0.9rem",
        borderLeft: "3px solid var(--primary-default)",
        background: "var(--color-highlight-soft)",
        borderRadius: "0 6px 6px 0",
        display: "flex",
        alignItems: "center",
        gap: "0.6rem",
      }}
    >
      <code
        style={{
          flex: 1,
          fontSize: "0.75rem",
          fontFamily: "monospace",
          color: "var(--text-default)",
          wordBreak: "break-all",
          lineHeight: 1.5,
        }}
      >
        $ {command}
      </code>
      <button
        type="button"
        onClick={copy}
        style={{
          flexShrink: 0,
          padding: "0.2rem 0.55rem",
          fontSize: "0.7rem",
          borderRadius: "4px",
          border: "1px solid var(--primary-default)",
          background: "transparent",
          color: copied ? "var(--color-status-good)" : "var(--primary-default)",
          cursor: "pointer",
          transition: "color 0.15s",
          fontWeight: 500,
        }}
      >
        {copied ? "✓ Copied" : "Copy"}
      </button>
    </div>
  );
}

// ─── Defer expand panel ─────────────────────────────────────────────────────

function DeferPanel({
  deferOption,
  onConfirm,
  onCancel,
}: {
  deferOption: ComparativeDecision["options"][number] | undefined;
  onConfirm: (until: string, reason: string) => void;
  onCancel: () => void;
}) {
  const [deferUntil, setDeferUntil] = useState("Next sprint");
  const [reason, setReason] = useState("");
  const canConfirm = reason.trim().length > 0;

  return (
    <div
      style={{
        marginTop: "0.75rem",
        paddingTop: "0.75rem",
        borderTop: "1px solid var(--border-default)",
      }}
    >
      {deferOption && (deferOption.risk || deferOption.delay) && (
        <div style={{ marginBottom: "0.65rem" }}>
          <p
            style={{
              fontSize: "0.7rem",
              fontWeight: 600,
              color: "var(--text-muted)",
              textTransform: "uppercase",
              letterSpacing: "0.06em",
              margin: "0 0 0.35rem",
            }}
          >
            If you defer
          </p>
          {deferOption.risk && (
            <p style={{ fontSize: "0.8rem", color: "var(--text-muted)", margin: "0 0 0.2rem" }}>
              Risk: {deferOption.risk}
            </p>
          )}
          {deferOption.delay && deferOption.delay !== "none" && (
            <p style={{ fontSize: "0.8rem", color: "var(--text-muted)", margin: 0 }}>
              {deferOption.delay}
            </p>
          )}
        </div>
      )}

      <label
        style={{ display: "block", fontSize: "0.75rem", color: "var(--text-muted)", marginBottom: "0.4rem" }}
      >
        Defer until
        <select
          value={deferUntil}
          onChange={(e) => setDeferUntil(e.target.value)}
          style={{
            display: "block",
            width: "100%",
            marginTop: "0.25rem",
            padding: "0.35rem 0.5rem",
            fontSize: "0.8rem",
            borderRadius: "6px",
            border: "1px solid var(--border-default)",
            background: "var(--bg-surface)",
            color: "var(--text-default)",
          }}
        >
          {DEFER_OPTIONS.map((opt) => (
            <option key={opt} value={opt}>
              {opt}
            </option>
          ))}
        </select>
      </label>

      <label
        style={{
          display: "block",
          fontSize: "0.75rem",
          color: "var(--text-muted)",
          marginTop: "0.5rem",
        }}
      >
        Reason <span style={{ color: "var(--color-status-critical)" }}>*</span>
        <input
          type="text"
          placeholder="Required for audit trail"
          value={reason}
          onChange={(e) => setReason(e.target.value)}
          style={{
            display: "block",
            width: "100%",
            marginTop: "0.25rem",
            padding: "0.35rem 0.5rem",
            fontSize: "0.8rem",
            borderRadius: "6px",
            border: "1px solid var(--border-default)",
            background: "var(--bg-surface)",
            color: "var(--text-default)",
            boxSizing: "border-box",
            outline: "none",
          }}
        />
      </label>

      <div style={{ display: "flex", gap: "0.5rem", marginTop: "0.65rem" }}>
        <button
          type="button"
          disabled={!canConfirm}
          onClick={() => onConfirm(deferUntil, reason)}
          style={{
            flex: 1,
            padding: "0.4rem",
            fontSize: "0.8rem",
            fontWeight: 500,
            borderRadius: "6px",
            border: "none",
            background: canConfirm ? "var(--primary-default)" : "var(--border-default)",
            color: canConfirm ? "var(--color-on-primary)" : "var(--text-muted)",
            cursor: canConfirm ? "pointer" : "not-allowed",
            transition: "background 0.15s",
          }}
        >
          Confirm defer
        </button>
        <button
          type="button"
          onClick={onCancel}
          style={{
            padding: "0.4rem 0.75rem",
            fontSize: "0.8rem",
            borderRadius: "6px",
            border: "1px solid var(--border-default)",
            background: "transparent",
            color: "var(--text-muted)",
            cursor: "pointer",
          }}
        >
          Cancel
        </button>
      </div>
    </div>
  );
}

// ─── Single decision card ────────────────────────────────────────────────────

function DecisionCard({
  decision,
  scanId,
  profile,
  projectRoot,
  githubRepoUrl,
  onOpenDetails,
  onFixNow,
}: {
  decision: ComparativeDecision;
  scanId: string | undefined;
  profile: string;
  projectRoot?: string;
  githubRepoUrl?: string | null;
  onOpenDetails?: () => void;
  onFixNow?: () => void;
}) {
  const [mode, setMode] = useState<"default" | "fix" | "defer" | "open">("default");
  const [actionPending, setActionPending] = useState(false);
  const [actionError, setActionError] = useState<string | null>(null);

  const recordDecisionAction = async (action: string, decisionReason = "") => {
    setActionPending(true);
    setActionError(null);
    try {
      const fingerprint = decision.finding_id ?? decision.decision_id;
      const response = await postDecisionAction(decision.decision_id, {
        action,
        finding_id: decision.finding_id,
        finding_fingerprint: fingerprint,
        finding_category: decision.rule_id ?? "",
        decision_reason: decisionReason,
      });
      if (!response.ok) {
        throw new Error("Decision action failed");
      }
      setMode("default");
    } catch {
      setActionError("Could not record decision — try again.");
    } finally {
      setActionPending(false);
    }
  };

  const fixOption = decision.options.find((o) => o.recommended) ?? decision.options[0];
  const deferOption = decision.options.find((o) => !o.recommended) ?? decision.options[1];

  const displayId = extractRuleId(decision);
  const command =
    // Use || not ?? — backend may return "" which is falsy but not nullish
    decision.command ||
    (decision.finding_id
      ? `venruk fix${scanId ? ` --scan ${scanId}` : ""} --finding ${decision.finding_id}`
      : "");

  const impact = fixOption?.impact ?? "";
  const cost = fixOption?.cost ?? "—";
  const confidence = fixOption ? `${(fixOption.confidence * 100).toFixed(0)}%` : "—";

  return (
    <article
      style={{
        padding: "0.875rem 1rem",
        borderRadius: "8px",
        border: "1px solid var(--border-default)",
        background: "var(--bg-surface)",
      }}
    >
      {/* Row 1: severity badge + title */}
      <div style={{ display: "flex", alignItems: "center", gap: "0.5rem", flexWrap: "wrap" }}>
        <SeverityBadge severity={displayEnum(decision.severity, "medium")} />
        <span style={{ fontWeight: 600, fontSize: "0.875rem", lineHeight: 1.3 }}>
          {displayTitle(decision.title)}
        </span>
      </div>

      {/* Row 2: CVE / finding ID */}
      {displayId ? (
        <p
          style={{
            fontSize: "0.72rem",
            fontFamily: "monospace",
            color: "var(--text-muted)",
            margin: "0.25rem 0 0",
          }}
        >
          {displayId}
        </p>
      ) : null}

      {/* Row 3: impact */}
      {impact ? (
        <p style={{ fontSize: "0.8rem", color: "var(--text-default)", margin: "0.3rem 0 0" }}>
          Impact: {impact}
        </p>
      ) : null}

      {/* Row 4: cost + confidence */}
      <p style={{ fontSize: "0.75rem", color: "var(--text-muted)", margin: "0.2rem 0 0" }}>
        Cost: {cost} · Confidence: {confidence}
      </p>

      {/* Action buttons — only in default mode */}
      {mode === "default" ? (
        <div className="decision-action-row">
          <button
            type="button"
            disabled={actionPending}
            onClick={() => {
              void recordDecisionAction("fix_now");
              if (onFixNow) {
                onFixNow();
                return;
              }
              setMode("fix");
            }}
            style={{
              padding: "0.3rem 0.7rem",
              fontSize: "0.75rem",
              fontWeight: 600,
              borderRadius: "6px",
              border: "1px solid var(--primary-default)",
              background: "var(--color-highlight-soft)",
              color: "var(--primary-default)",
              cursor: "pointer",
            }}
          >
            Fix now ▶
          </button>
          <button
            type="button"
            onClick={() => setMode("open")}
            style={{
              padding: "0.3rem 0.7rem",
              fontSize: "0.75rem",
              borderRadius: "6px",
              border: "1px solid var(--border-default)",
              background: "transparent",
              color: "var(--text-muted)",
              cursor: "pointer",
            }}
          >
            {getPreferredIde() ? `Open in ${preferredIdeLabel(getPreferredIde())} ↗` : "Open Code ↗"}
          </button>
          <button
            type="button"
            onClick={onOpenDetails}
            style={{
              padding: "0.3rem 0.7rem",
              fontSize: "0.75rem",
              borderRadius: "6px",
              border: "1px solid var(--border-default)",
              background: "transparent",
              color: "var(--text-muted)",
              cursor: "pointer",
            }}
          >
            Details
          </button>
          <button
            type="button"
            onClick={() => setMode("defer")}
            style={{
              padding: "0.3rem 0.7rem",
              fontSize: "0.75rem",
              borderRadius: "6px",
              border: "1px solid var(--border-default)",
              background: "transparent",
              color: "var(--text-muted)",
              cursor: "pointer",
            }}
          >
            Defer →
          </button>
          <button
            type="button"
            style={{
              padding: "0.3rem 0.7rem",
              fontSize: "0.75rem",
              borderRadius: "6px",
              border: "1px solid var(--border-default)",
              background: "transparent",
              color: "var(--text-muted)",
              cursor: "pointer",
            }}
          >
            Assign
          </button>
          <button
            type="button"
            style={{
              padding: "0.3rem 0.7rem",
              fontSize: "0.75rem",
              borderRadius: "6px",
              border: "1px solid var(--border-default)",
              background: "transparent",
              color: "var(--text-muted)",
              cursor: "pointer",
            }}
          >
            Dismiss
          </button>
        </div>
      ) : null}

      {/* Fix now — expanded: inline command + copy */}
      {mode === "fix" ? (
        <>
          {command ? <FixCommandPanel command={command} /> : null}
          <button
            type="button"
            onClick={() => setMode("default")}
            style={{
              display: "inline-block",
              marginTop: "0.5rem",
              padding: "0.25rem 0.55rem",
              fontSize: "0.72rem",
              borderRadius: "6px",
              border: "1px solid var(--border-default)",
              background: "transparent",
              color: "var(--text-muted)",
              cursor: "pointer",
            }}
          >
            ✕ Close
          </button>
        </>
      ) : null}

      {mode === "open" ? (
        <OpenCodePanel
          decision={decision}
          projectRoot={projectRoot}
          githubRepoUrl={githubRepoUrl}
          onClose={() => setMode("default")}
        />
      ) : null}

      {/* Defer — expanded inline */}
      {mode === "defer" ? (
        <DeferPanel
          deferOption={deferOption}
          onConfirm={(_until, reason) => {
            void recordDecisionAction("defer", reason);
          }}
          onCancel={() => setMode("default")}
        />
      ) : null}
      {actionError ? (
        <p style={{ fontSize: "0.72rem", color: "var(--severity-critical)", marginTop: "0.4rem" }}>
          {actionError}
        </p>
      ) : null}
    </article>
  );
}

// ─── Simple item card (non-comparative fallback) ─────────────────────────────

function SimpleItemCard({ item, onOpenDetails }: { item: DecisionItem; onOpenDetails?: () => void }) {
  return (
    <article
      role={onOpenDetails ? "button" : undefined}
      tabIndex={onOpenDetails ? 0 : undefined}
      onClick={onOpenDetails}
      onKeyDown={
        onOpenDetails
          ? (event) => {
              if (event.key === "Enter" || event.key === " ") {
                event.preventDefault();
                onOpenDetails();
              }
            }
          : undefined
      }
      style={{
        padding: "0.875rem 1rem",
        borderRadius: "8px",
        border: "1px solid var(--border-default)",
        background: "var(--bg-surface)",
        cursor: onOpenDetails ? "pointer" : "default",
      }}
    >
      <div style={{ display: "flex", alignItems: "center", gap: "0.5rem", flexWrap: "wrap" }}>
        <SeverityBadge severity={displayEnum(item.severity, "medium")} />
        <span style={{ fontWeight: 600, fontSize: "0.875rem" }}>{displayTitle(item.title)}</span>
      </div>
      {item.rationale ? (
        <p style={{ fontSize: "0.75rem", color: "var(--text-muted)", margin: "0.3rem 0 0" }}>
          {displayTitle(item.rationale, 160)}
        </p>
      ) : null}
      <p style={{ fontSize: "0.75rem", color: "var(--text-muted)", margin: "0.2rem 0 0" }}>
        Effort {displayEnum(item.effort_band)} · Confidence{" "}
        {item.confidence ? `${(Number(item.confidence) * 100).toFixed(0)}%` : "—"}
      </p>
      {item.command ? (
        <code
          style={{
            display: "block",
            marginTop: "0.4rem",
            fontSize: "0.72rem",
            fontFamily: "monospace",
            color: "var(--text-muted)",
          }}
        >
          $ {item.command}
        </code>
      ) : null}
    </article>
  );
}

// ─── Widget ──────────────────────────────────────────────────────────────────

const FORENSIC_PAGE_SIZE = 10;

function densityVisibleLimit(density: Density): number | null {
  switch (density) {
    case "summary":
      return 3;
    case "standard":
      return 5;
    case "forensic":
      return null;
    default:
      return 5;
  }
}

function DecisionQueueWidget({ dto, profile, density }: BatchAWidgetProps<DecisionQueueDTO>) {
  const router = useRouter();
  const densityCtx = useWorkspaceDensityOptional();
  const findingDetail = useFindingDetailOptional();
  const [forensicPage, setForensicPage] = useState(0);

  useEffect(() => {
    setForensicPage(0);
  }, [density]);

  const sortedComparative = useMemo(
    () => sortDecisions((dto.decisions ?? []) as ComparativeDecision[]),
    [dto.decisions],
  );

  const sortedItems = useMemo(
    () =>
      [...(dto.items ?? [])].sort(
        (a, b) => sevRank(a.severity) - sevRank(b.severity),
      ) as DecisionItem[],
    [dto.items],
  );

  const hasComparative = sortedComparative.length > 0;
  const totalCount = hasComparative ? sortedComparative.length : sortedItems.length;
  const visibleLimit = densityVisibleLimit(density);
  const isForensic = density === "forensic";

  const visibleStart = isForensic ? forensicPage * FORENSIC_PAGE_SIZE : 0;
  const visibleEnd = isForensic
    ? Math.min(totalCount, visibleStart + FORENSIC_PAGE_SIZE)
    : visibleLimit ?? totalCount;

  const visible = hasComparative
    ? sortedComparative.slice(visibleStart, visibleEnd)
    : sortedItems.slice(visibleStart, visibleEnd);

  const subtitle = isForensic
    ? `${totalCount} decision${totalCount === 1 ? "" : "s"}`
    : `${Math.min(visibleLimit ?? totalCount, totalCount)} of ${totalCount} decision${totalCount === 1 ? "" : "s"}`;

  const showViewAll =
    !isForensic && visibleLimit !== null && totalCount > visibleLimit && densityCtx !== null;

  const forensicPageCount = Math.ceil(totalCount / FORENSIC_PAGE_SIZE);
  const scanId = dto.scan_id;

  const metaQuery = useQuery({
    queryKey: ["workspace", "meta"],
    queryFn: async () => {
      const res = await fetchWorkspaceMeta();
      if (!res.ok) {
        throw new Error(`meta ${res.status}`);
      }
      return (await res.json()) as {
        project_root?: string;
        github_repo_url?: string | null;
      };
    },
    staleTime: 30_000,
  });

  return (
    <WidgetFrame title="Decision Queue" subtitle={subtitle}>
      <div style={{ display: "flex", flexDirection: "column", gap: "0.5rem" }}>
        {hasComparative
          ? (visible as ComparativeDecision[]).map((decision) => (
              <DecisionCard
                key={decision.decision_id}
                decision={decision}
                scanId={scanId}
                profile={profile ?? "developer"}
                projectRoot={metaQuery.data?.project_root}
                githubRepoUrl={metaQuery.data?.github_repo_url}
                onOpenDetails={
                  findingDetail
                    ? () => findingDetail.openFinding(decisionToFindingDetail(decision))
                    : undefined
                }
                onFixNow={
                  decision.finding_id
                    ? () => router.push(buildExecutionBridgeUrl({ findingId: decision.finding_id! }))
                    : undefined
                }
              />
            ))
          : (visible as DecisionItem[]).map((item, idx) => (
              <SimpleItemCard
                key={`${visibleStart}-${idx}`}
                item={item}
                onOpenDetails={
                  findingDetail
                    ? () => findingDetail.openFinding(decisionItemToFindingDetail(item, visibleStart + idx))
                    : undefined
                }
              />
            ))}

        {showViewAll ? (
          <button
            type="button"
            onClick={() => {
              densityCtx?.setDensity("forensic");
              setForensicPage(0);
            }}
            style={{
              alignSelf: "center",
              marginTop: "0.25rem",
              padding: "0.35rem 0.75rem",
              fontSize: "0.75rem",
              fontWeight: 500,
              borderRadius: "6px",
              border: "none",
              background: "transparent",
              color: "var(--primary-default)",
              cursor: "pointer",
            }}
          >
            View all →
          </button>
        ) : null}

        {isForensic && forensicPageCount > 1 ? (
          <div
            style={{
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              gap: "0.75rem",
              paddingTop: "0.35rem",
            }}
          >
            <button
              type="button"
              disabled={forensicPage === 0}
              onClick={() => setForensicPage((page) => Math.max(0, page - 1))}
              style={{
                padding: "0.25rem 0.55rem",
                fontSize: "0.72rem",
                borderRadius: "6px",
                border: "1px solid var(--border-default)",
                background: "transparent",
                color: forensicPage === 0 ? "var(--text-muted)" : "var(--text-default)",
                cursor: forensicPage === 0 ? "not-allowed" : "pointer",
              }}
            >
              ← Prev
            </button>
            <span style={{ fontSize: "0.72rem", color: "var(--text-muted)" }}>
              Page {forensicPage + 1} of {forensicPageCount}
            </span>
            <button
              type="button"
              disabled={forensicPage >= forensicPageCount - 1}
              onClick={() => setForensicPage((page) => Math.min(forensicPageCount - 1, page + 1))}
              style={{
                padding: "0.25rem 0.55rem",
                fontSize: "0.72rem",
                borderRadius: "6px",
                border: "1px solid var(--border-default)",
                background: "transparent",
                color:
                  forensicPage >= forensicPageCount - 1
                    ? "var(--text-muted)"
                    : "var(--text-default)",
                cursor: forensicPage >= forensicPageCount - 1 ? "not-allowed" : "pointer",
              }}
            >
              Next →
            </button>
          </div>
        ) : null}
      </div>
    </WidgetFrame>
  );
}

export default memo(DecisionQueueWidget);
