"use client";

import React from "react";

import type { ValidationResult } from "@/lib/execution-api";
import ConfidenceBadge from "@/vds/components/ConfidenceBadge";
import EmptyState from "@/vds/primitives/EmptyState";
import ErrorState from "@/vds/primitives/ErrorState";
import Skeleton from "@/vds/primitives/Skeleton";

interface ExecutionValidationPanelProps {
  loading: boolean;
  error: Error | null;
  validation: ValidationResult | null;
  onRetry?: () => void;
}

const CHECKS: Array<{ key: keyof ValidationResult; label: string }> = [
  { key: "compile", label: "Compile" },
  { key: "tests", label: "Tests" },
  { key: "security", label: "Security" },
  { key: "architecture", label: "Architecture" },
  { key: "benchmarks", label: "Benchmarks" },
  { key: "regression", label: "Regression" },
  { key: "quality_gates", label: "Quality gates" },
];

export default function ExecutionValidationPanel({
  loading,
  error,
  validation,
  onRetry,
}: ExecutionValidationPanelProps) {
  if (loading) {
    return (
      <section className="glass-panel" aria-label="Validation status" style={{ padding: "1rem" }}>
        <h3 className="text-sm font-bold" style={{ margin: "0 0 0.75rem" }}>
          Validation status
        </h3>
        <Skeleton lines={4} />
      </section>
    );
  }

  if (error) {
    return (
      <ErrorState
        title="Validation unavailable"
        message={error.message}
        onRetry={onRetry}
      />
    );
  }

  if (!validation) {
    return (
      <EmptyState
        title="No validation yet"
        description="Select a fix suggestion to run policy, test, and scanner re-check."
      />
    );
  }

  const confidenceLabel =
    validation.recommended_action === "auto_apply"
      ? "high"
      : validation.recommended_action === "human_review"
        ? "medium"
        : "low";

  return (
    <section className="glass-panel" aria-label="Validation status" style={{ padding: "1rem" }}>
      <div style={{ display: "flex", justifyContent: "space-between", gap: "0.5rem", marginBottom: "0.75rem" }}>
        <h3 className="text-sm font-bold" style={{ margin: 0 }}>
          Validation status
        </h3>
        <ConfidenceBadge level={confidenceLabel} />
      </div>
      <ul style={{ margin: 0, padding: 0, listStyle: "none", display: "grid", gap: "0.35rem" }}>
        {CHECKS.map(({ key, label }) => {
          const passed = Boolean(validation[key]);
          return (
            <li
              key={key}
              className="text-sm"
              style={{ display: "flex", justifyContent: "space-between", gap: "0.5rem" }}
            >
              <span>{label}</span>
              <span style={{ color: passed ? "var(--color-status-good)" : "var(--color-status-warn)" }}>
                {passed ? "Pass" : "Pending"}
              </span>
            </li>
          );
        })}
      </ul>
      <p className="text-xs text-muted" style={{ marginTop: "0.75rem", marginBottom: 0 }}>
        Overall: {validation.passed ? "Ready for review" : "Needs attention"} ·{" "}
        {validation.recommended_action?.replace(/_/g, " ") ?? "human review"}
      </p>
    </section>
  );
}
