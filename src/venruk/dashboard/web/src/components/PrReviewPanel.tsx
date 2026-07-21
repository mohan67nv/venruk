"use client";

import React, { useEffect, useState } from "react";

import { fetchCopilotChat, fetchCopilotExplain, fetchCopilotPanel } from "@/lib/v1-api";
import { VENRUK_AI_LABEL } from "@/lib/entitlements";
import { Button, Input } from "@/vds";

interface PrReviewPanelProps {
  open: boolean;
  onClose: () => void;
  activePrLabel?: string | null;
}

export default function PrReviewPanel({ open, onClose, activePrLabel }: PrReviewPanelProps) {
  const [query, setQuery] = useState("Summarize PR review findings and cite evidence.");
  const [answer, setAnswer] = useState<string | null>(null);
  const [citations, setCitations] = useState<string[]>([]);
  const [panelSummary, setPanelSummary] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!open) {
      return undefined;
    }
    let cancelled = false;
    setError(null);
    void fetchCopilotPanel()
      .then((panel) => {
        if (cancelled) {
          return;
        }
        const widgets = panel.copilot?.widgets ?? [];
        const review = widgets.find((w) => w.type === "review_summary");
        const status = String(review?.data?.status ?? "unknown");
        const findings = Number(review?.data?.finding_count ?? 0);
        setPanelSummary(`${status} · ${findings} findings`);
      })
      .catch(() => {
        if (!cancelled) {
          setPanelSummary(null);
        }
      });

    void fetchCopilotExplain("health")
      .then((payload) => {
        if (cancelled) {
          return;
        }
        setAnswer(payload.answer?.answer ?? null);
        const cites = payload.answer?.citations ?? [];
        setCitations(
          cites.map((c) => (typeof c === "string" ? c : c.label ?? c.source ?? "")).filter(Boolean),
        );
      })
      .catch(() => undefined);

    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        onClose();
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => {
      cancelled = true;
      window.removeEventListener("keydown", onKeyDown);
    };
  }, [onClose, open]);

  if (!open) {
    return null;
  }

  const askVenrukAi = async () => {
    setLoading(true);
    setError(null);
    try {
      const payload = await fetchCopilotChat(query);
      setAnswer(payload.answer?.answer ?? "No answer returned.");
      const cites = payload.answer?.citations ?? [];
      setCitations(
        cites.map((c) => (typeof c === "string" ? c : c.label ?? c.source ?? "")).filter(Boolean),
      );
    } catch {
      setError(`${VENRUK_AI_LABEL} request failed. Ensure product.copilot is enabled.`);
    } finally {
      setLoading(false);
    }
  };

  return (
    <aside
      role="dialog"
      aria-label="PR review"
      style={{
        position: "fixed",
        top: 0,
        right: 0,
        width: "min(24rem, 96vw)",
        height: "100vh",
        zIndex: 60,
        borderLeft: "1px solid var(--border-subtle, rgba(255,255,255,0.12))",
        background: "var(--surface-elevated, var(--bg-elevated, #1a1a22))",
        boxShadow: "var(--shadow-lg, 0 12px 40px rgba(0,0,0,0.35))",
        display: "grid",
        gridTemplateRows: "auto 1fr auto",
        padding: "1rem",
        gap: "0.75rem",
      }}
    >
      <header>
        <div style={{ display: "flex", justifyContent: "space-between", gap: "0.5rem" }}>
          <div>
            <strong>PR Review</strong>
            {activePrLabel ? (
              <p className="text-muted" style={{ margin: "0.25rem 0 0", fontSize: "0.75rem" }}>
                {activePrLabel}
              </p>
            ) : null}
            {panelSummary ? (
              <p className="text-muted" style={{ margin: "0.15rem 0 0", fontSize: "0.6875rem" }}>
                {panelSummary}
              </p>
            ) : null}
          </div>
          <button type="button" className="workspace-topbar-meta-action" onClick={onClose} aria-label="Close PR review">
            ✕
          </button>
        </div>
      </header>

      <div style={{ overflow: "auto", minHeight: 0 }}>
        {answer ? (
          <p style={{ fontSize: "0.875rem", lineHeight: 1.5, margin: 0 }}>{answer}</p>
        ) : (
          <p className="text-muted" style={{ fontSize: "0.8125rem" }}>
            Ask {VENRUK_AI_LABEL} about PR findings, risk, and remediation.
          </p>
        )}
        {citations.length > 0 ? (
          <ul style={{ margin: "0.75rem 0 0", paddingLeft: "1.1rem", fontSize: "0.75rem" }}>
            {citations.filter(Boolean).map((cite) => (
              <li key={cite}>{cite}</li>
            ))}
          </ul>
        ) : null}
        {error ? (
          <p className="text-muted" style={{ marginTop: "0.75rem", fontSize: "0.8125rem" }}>
            {error}
          </p>
        ) : null}
      </div>

      <form
        style={{ display: "grid", gap: "0.5rem" }}
        onSubmit={(event) => {
          event.preventDefault();
          void askVenrukAi();
        }}
      >
        <Input label="Question" value={query} onChange={(event) => setQuery(event.target.value)} />
        <Button type="submit" disabled={loading}>
          {loading ? "Asking…" : `Ask ${VENRUK_AI_LABEL}`}
        </Button>
      </form>
    </aside>
  );
}
