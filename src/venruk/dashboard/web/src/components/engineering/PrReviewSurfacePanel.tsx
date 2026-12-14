"use client";

import React, { useEffect, useState } from "react";

import { fetchCopilotChat, fetchCopilotExplain, fetchCopilotPanel } from "@/lib/v1-api";
import { VENRUK_AI_LABEL } from "@/lib/entitlements";
import Button from "@/vds/primitives/Button";
import Card from "@/vds/primitives/Card";
import Input from "@/vds/primitives/Input";

/** M026 — PR Review surface (full page, not only overlay) */
export default function PrReviewSurfacePanel() {
  const [query, setQuery] = useState("Summarize PR review findings and cite evidence.");
  const [answer, setAnswer] = useState<string | null>(null);
  const [citations, setCitations] = useState<string[]>([]);
  const [panelSummary, setPanelSummary] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    void fetchCopilotPanel()
      .then((panel) => {
        if (cancelled) return;
        const widgets = panel.copilot?.widgets ?? [];
        const review = widgets.find((w) => w.type === "review_summary");
        const status = String(review?.data?.status ?? "unknown");
        const findings = Number(review?.data?.finding_count ?? 0);
        setPanelSummary(`${status} · ${findings} findings`);
      })
      .catch(() => {
        if (!cancelled) setPanelSummary(null);
      });

    void fetchCopilotExplain("health")
      .then((payload) => {
        if (cancelled) return;
        setAnswer(payload.answer?.answer ?? null);
        const cites = payload.answer?.citations ?? [];
        setCitations(
          cites.map((c) => (typeof c === "string" ? c : c.label ?? c.source ?? "")).filter(Boolean),
        );
      })
      .catch(() => undefined);

    return () => {
      cancelled = true;
    };
  }, []);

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
    } catch (err) {
      setError(err instanceof Error ? err.message : "Request failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ display: "grid", gap: "var(--space-4)" }}>
      <header>
        <h1 className="text-xl font-bold" style={{ margin: 0 }}>
          PR Review
        </h1>
        <p className="text-muted" style={{ marginTop: "var(--space-1)" }}>
          Inline findings, AI summary, and approve-gated review actions.
        </p>
      </header>

      <div
        style={{
          display: "grid",
          gap: "var(--space-3)",
          gridTemplateColumns: "minmax(0, 1.2fr) minmax(280px, 0.8fr)",
        }}
      >
        <Card className="glass-panel">
          <h2 className="text-sm font-semibold" style={{ marginTop: 0 }}>
            PR summary ({VENRUK_AI_LABEL})
          </h2>
          <p className="text-muted text-sm">{panelSummary ?? "Waiting for review context…"}</p>
          {error ? (
            <p className="text-sm" style={{ color: "var(--danger, #f87171)" }}>
              {error}
            </p>
          ) : null}
          <p style={{ whiteSpace: "pre-wrap" }}>
            {answer ?? "Ask Venruk AI for a grounded review summary."}
          </p>
          {citations.length ? (
            <ul className="text-sm text-muted">
              {citations.map((cite) => (
                <li key={cite}>{cite}</li>
              ))}
            </ul>
          ) : null}
        </Card>

        <Card className="glass-panel">
          <h2 className="text-sm font-semibold" style={{ marginTop: 0 }}>
            Ask {VENRUK_AI_LABEL}
          </h2>
          <div style={{ display: "grid", gap: "var(--space-2)" }}>
            <Input value={query} onChange={(event) => setQuery(event.target.value)} />
            <Button type="button" variant="primary" disabled={loading} onClick={() => void askVenrukAi()}>
              {loading ? "Thinking…" : "Generate review"}
            </Button>
          </div>
          <p className="text-muted text-sm" style={{ marginBottom: 0 }}>
            Diff panes and file annotations deepen in a follow-up pass — summary + actions land first.
          </p>
        </Card>
      </div>
    </div>
  );
}
