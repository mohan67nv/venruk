"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import { fetchCopilotChat } from "@/lib/v1-api";
import {
  UPGRADE_CTA,
  VENRUK_AI_LABEL,
  ghostForFeature,
  isEntitlementGranted,
} from "@/lib/entitlements";
import { useAccountEntitlements } from "@/lib/hooks/useAccountEntitlements";
import Button from "@/vds/primitives/Button";
import Card from "@/vds/primitives/Card";
import EmptyState from "@/vds/primitives/EmptyState";
import Input from "@/vds/primitives/Input";

const SESSION_KEY = "venruk.ai.session_id";

const STARTER_PROMPTS = [
  "What needs attention in this repository?",
  "Summarize security findings with evidence.",
  "Explain the architecture health score.",
  "What should I fix first on the decision queue?",
] as const;

interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  text: string;
  citations?: string[];
}

function newSessionId(): string {
  if (typeof crypto !== "undefined" && "randomUUID" in crypto) {
    return crypto.randomUUID();
  }
  return `venruk-ai-${Date.now()}`;
}

function loadSessionId(): string {
  if (typeof window === "undefined") {
    return newSessionId();
  }
  try {
    const existing = window.sessionStorage.getItem(SESSION_KEY);
    if (existing) {
      return existing;
    }
    const created = newSessionId();
    window.sessionStorage.setItem(SESSION_KEY, created);
    return created;
  } catch {
    return newSessionId();
  }
}

function parseCitations(raw: Array<string | { label?: string; source?: string }> | undefined): string[] {
  return (raw ?? [])
    .map((item) => (typeof item === "string" ? item : item.label ?? item.source ?? ""))
    .filter(Boolean);
}

/** M035 / K-12 — general assistant at `/venruk-ai` (alias `/copilot`). */
export default function VenrukAiChatPanel() {
  const account = useAccountEntitlements();
  const [sessionId] = useState(loadSessionId);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const scrollRef = useRef<HTMLDivElement>(null);

  const venrukAiGranted = isEntitlementGranted(account.entitlements, "venruk_ai");
  const ghost = ghostForFeature(account.payload?.ghost_features ?? [], "venruk_ai");

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
  }, [messages, loading]);

  const sendQuery = useCallback(
    async (text: string) => {
      const trimmed = text.trim();
      if (!trimmed || loading || !venrukAiGranted) {
        return;
      }
      setError(null);
      setLoading(true);
      setQuery("");
      const userMessage: ChatMessage = {
        id: `user-${Date.now()}`,
        role: "user",
        text: trimmed,
      };
      setMessages((prev) => [...prev, userMessage]);
      void account.touchFeature("venruk_ai");
      try {
        const payload = await fetchCopilotChat(trimmed, sessionId);
        const answer = payload.answer?.answer ?? "No answer returned.";
        const citations = parseCitations(payload.answer?.citations);
        setMessages((prev) => [
          ...prev,
          {
            id: `assistant-${Date.now()}`,
            role: "assistant",
            text: answer,
            citations,
          },
        ]);
      } catch {
        setError(`${VENRUK_AI_LABEL} is unavailable. Check tier access and product.copilot on the server.`);
      } finally {
        setLoading(false);
      }
    },
    [account, loading, sessionId, venrukAiGranted],
  );

  if (account.loading) {
    return (
      <Card>
        <p className="text-muted" style={{ margin: 0, padding: "var(--space-3)" }}>
          Loading {VENRUK_AI_LABEL}…
        </p>
      </Card>
    );
  }

  if (!venrukAiGranted) {
    return (
      <EmptyState
        title={`${VENRUK_AI_LABEL} requires Pro`}
        description={ghost?.message ?? `${UPGRADE_CTA} to ask governed questions with workspace evidence.`}
      />
    );
  }

  return (
    <div
      className="venruk-ai-chat"
      style={{ display: "grid", gridTemplateRows: "auto 1fr auto auto", gap: "var(--space-3)", minHeight: "min(70vh, 40rem)" }}
    >
      <header>
        <p className="text-muted" style={{ margin: 0, fontSize: "0.75rem", letterSpacing: "0.08em", textTransform: "uppercase" }}>
          M035 · K-12
        </p>
        <h1 className="text-xl font-bold" style={{ margin: "var(--space-2) 0 0" }}>
          {VENRUK_AI_LABEL}
        </h1>
        <p className="text-muted" style={{ marginTop: "var(--space-1)" }}>
          Governed assistant — answers cite scan and workspace evidence, not generic chat.
        </p>
      </header>

      <div
        ref={scrollRef}
        style={{
          overflow: "auto",
          display: "grid",
          gap: "var(--space-2)",
          alignContent: "start",
          padding: "var(--space-1)",
          border: "1px solid var(--border-subtle, rgba(255,255,255,0.08))",
          borderRadius: "var(--radius-md, 8px)",
          background: "var(--surface-base, rgba(0,0,0,0.15))",
        }}
      >
        {messages.length === 0 ? (
          <p className="text-muted" style={{ margin: "var(--space-3)", fontSize: "0.875rem" }}>
            Ask about findings, architecture, security reachability, or what to fix next.
          </p>
        ) : null}
        {messages.map((message) => (
          <Card key={message.id} className={message.role === "user" ? "venruk-ai-chat__user" : "venruk-ai-chat__assistant"}>
            <div style={{ padding: "var(--space-3)" }}>
              <p className="text-muted" style={{ margin: 0, fontSize: "0.6875rem", textTransform: "uppercase" }}>
                {message.role === "user" ? "You" : VENRUK_AI_LABEL}
              </p>
              <p style={{ margin: "0.35rem 0 0", fontSize: "0.875rem", lineHeight: 1.5, whiteSpace: "pre-wrap" }}>
                {message.text}
              </p>
              {message.citations && message.citations.length > 0 ? (
                <ul style={{ margin: "0.75rem 0 0", paddingLeft: "1.1rem", fontSize: "0.75rem" }}>
                  {message.citations.map((cite) => (
                    <li key={cite}>{cite}</li>
                  ))}
                </ul>
              ) : null}
            </div>
          </Card>
        ))}
        {loading ? (
          <p className="text-muted" style={{ margin: "0 var(--space-3)", fontSize: "0.8125rem" }}>
            {VENRUK_AI_LABEL} is thinking…
          </p>
        ) : null}
      </div>

      {error ? (
        <p className="text-muted" style={{ margin: 0, fontSize: "0.8125rem" }}>
          {error}
        </p>
      ) : null}

      <div style={{ display: "flex", flexWrap: "wrap", gap: "var(--space-2)" }}>
        {STARTER_PROMPTS.map((prompt) => (
          <Button key={prompt} type="button" variant="ghost" size="sm" disabled={loading} onClick={() => void sendQuery(prompt)}>
            {prompt}
          </Button>
        ))}
      </div>

      <form
        style={{ display: "grid", gridTemplateColumns: "1fr auto", gap: "var(--space-2)", alignItems: "end" }}
        onSubmit={(event) => {
          event.preventDefault();
          void sendQuery(query);
        }}
      >
        <Input
          label={`Message ${VENRUK_AI_LABEL}`}
          value={query}
          onChange={(event) => setQuery(event.target.value)}
          placeholder="Ask with workspace context…"
        />
        <Button type="submit" disabled={loading || !query.trim()}>
          {loading ? "Sending…" : "Send"}
        </Button>
      </form>
    </div>
  );
}
