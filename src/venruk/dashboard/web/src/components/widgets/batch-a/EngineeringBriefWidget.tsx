"use client";

import React, { memo, useState } from "react";

import type { BatchAWidgetProps, EngineeringBriefDTO } from "@/lib/dtos/batch-a";
import { briefGreetingsFromLastScan } from "@/lib/time-aware-kicker";
import ProgressRing from "@/vds/primitives/ProgressRing";

function MetricChip({
  label,
  tone = "neutral",
}: {
  label: string;
  tone?: "neutral" | "good" | "warn" | "bad" | "declining" | "improving" | "stable";
}) {
  const colors: Record<string, string> = {
    neutral: "var(--text-default)",
    good: "var(--color-status-good)",
    warn: "var(--color-status-warn)",
    bad: "var(--color-status-bad)",
    declining: "var(--color-status-bad)",
    improving: "var(--color-status-good)",
    stable: "var(--color-status-neutral)",
  };
  return (
    <span className="engineering-brief-chip" style={{ color: colors[tone] ?? colors.neutral }}>
      {label}
    </span>
  );
}

function CopyCommand({ command }: { command: string }) {
  const [copied, setCopied] = useState(false);
  const copy = () => {
    void navigator.clipboard?.writeText(command);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };
  return (
    <div className="engineering-brief-command-row">
      <code className="engineering-brief-command">{command}</code>
      <button type="button" className="engineering-brief-copy" onClick={copy}>
        {copied ? "Copied" : "Copy"}
      </button>
    </div>
  );
}

function EngineeringBriefWidget({ dto, profile }: BatchAWidgetProps<EngineeringBriefDTO>) {
  const showCommand = profile === "developer" && dto.fix_command;
  const { kicker, headline } = briefGreetingsFromLastScan(dto.headline, dto.last_scan_at);
  const metricsTop = dto.metrics_top;
  const metricsAction = dto.metrics_action;
  const [evidenceOpen, setEvidenceOpen] = useState(false);

  const healthChip = metricsTop
    ? `${metricsTop.health_grade} ${metricsTop.health_score} / 100`
    : dto.health_grade && dto.health_score
      ? `${dto.health_grade} ${dto.health_score} / 100`
      : null;

  const confidencePct = metricsAction?.confidence_pct;
  const confidenceTone =
    confidencePct === undefined ? "neutral" : confidencePct >= 80 ? "good" : confidencePct >= 60 ? "warn" : "bad";

  const score = Number(metricsTop?.health_score ?? dto.health_score ?? 0);
  const grade = String(metricsTop?.health_grade ?? dto.health_grade ?? "—");
  const gradeTone =
    score >= 80 ? "success" : score >= 60 ? "warning" : score > 0 ? "danger" : "neutral";

  return (
    <section className="engineering-brief-hero glass-panel mock-fidelity-enter" aria-labelledby="engineering-brief-heading">
      <div className="engineering-brief-hero__layout">
        <ProgressRing
          value={score || 0}
          size={112}
          stroke={12}
          tone={gradeTone as "success" | "warning" | "danger" | "neutral"}
          label={<span className="engineering-brief-grade">{grade}</span>}
          sublabel={score ? `${score.toFixed(1)} / 100` : "—"}
          className="engineering-brief-hero__ring"
        />
        <div className="engineering-brief-hero__copy">
      <p className="engineering-brief-kicker text-xs text-muted">{kicker}</p>
      <h2 id="engineering-brief-heading" className="engineering-brief-headline">
        {headline}
      </h2>

      {metricsTop || healthChip ? (
        <div className="engineering-brief-metrics-row">
          {healthChip ? <MetricChip label={healthChip} tone="neutral" /> : null}
          {metricsTop?.health_delta_label ? (
            <MetricChip label={metricsTop.health_delta_label} tone={metricsTop.health_delta_tone ?? "stable"} />
          ) : null}
          {metricsTop?.new_findings_label ? (
            <MetricChip
              label={metricsTop.new_findings_label}
              tone={metricsTop.new_findings_label.startsWith("+") ? "bad" : "good"}
            />
          ) : null}
          {metricsTop?.architecture_label ? (
            <MetricChip
              label={metricsTop.architecture_label}
              tone={metricsTop.architecture_label.includes("stable") ? "good" : "warn"}
            />
          ) : null}
          {metricsTop?.benchmark_label ? (
            <MetricChip
              label={metricsTop.benchmark_label}
              tone={metricsTop.benchmark_label.startsWith("No") ? "good" : "warn"}
            />
          ) : null}
        </div>
      ) : null}

      {metricsAction ? (
        <div className="engineering-brief-metrics-row engineering-brief-metrics-row--action">
          <MetricChip label={`Effort: ${metricsAction.effort}`} />
          <MetricChip label={metricsAction.effort_hours} />
          {metricsAction.savings_hours ? (
            <MetricChip label={`Savings: ${metricsAction.savings_hours}h saved`} tone="good" />
          ) : null}
          {confidencePct !== undefined ? (
            <MetricChip label={`Confidence ${confidencePct}%`} tone={confidenceTone} />
          ) : null}
          <button
            type="button"
            className="engineering-brief-evidence-toggle"
            onClick={() => setEvidenceOpen((open) => !open)}
            aria-expanded={evidenceOpen}
          >
            Evidence {evidenceOpen ? "▴" : "▾"}
          </button>
        </div>
      ) : null}

      {evidenceOpen && metricsAction?.evidence_sources?.length ? (
        <p className="engineering-brief-evidence text-xs text-muted">
          {metricsAction.evidence_sources.join(" · ")}
        </p>
      ) : null}

      {dto.next_action || showCommand ? (
        <div className="engineering-brief-action-row">
          {dto.next_action ? (
            <div className="engineering-brief-next" role="status">
              <p className="engineering-brief-next-text">{dto.next_action}</p>
            </div>
          ) : null}
          {showCommand ? <CopyCommand command={dto.fix_command!} /> : null}
        </div>
      ) : null}
        </div>
      </div>
    </section>
  );
}

export default memo(EngineeringBriefWidget);
