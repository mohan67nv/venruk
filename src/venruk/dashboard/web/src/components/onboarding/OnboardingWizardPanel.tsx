"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import React, { useCallback, useState } from "react";

import { markOnboardingCompleted } from "@/lib/onboarding-prefs";
import { useToast } from "@/vds/primitives/Toast";
import Button from "@/vds/primitives/Button";
import Card from "@/vds/primitives/Card";

const STEPS = [
  {
    id: "welcome",
    title: "Welcome to Venruk",
    body: "Governed engineering intelligence: scan, understand, fix with proof, document, and learn — not just another PR bot.",
  },
  {
    id: "connect",
    title: "Connect your repository",
    body: "Point Venruk at the repo you ship from. Workspace settings and the engineering header repo selector share the same context.",
  },
  {
    id: "scan",
    title: "Run your first scan",
    body: "A baseline scan feeds the engineering dashboard, knowledge graph, and architecture lenses. Most teams see signal within a few minutes.",
  },
  {
    id: "explore",
    title: "Open the governed loop",
    body: "Review findings on Engineering, approve fixes on Execution, and publish passports from Knowledge when you are ready to document.",
  },
] as const;

/** M023 — Day-One onboarding wizard at `/onboarding`. */
export default function OnboardingWizardPanel() {
  const router = useRouter();
  const { pushToast } = useToast();
  const [stepIndex, setStepIndex] = useState(0);
  const [scanStarted, setScanStarted] = useState(false);
  const step = STEPS[stepIndex];
  const isLast = stepIndex >= STEPS.length - 1;

  const startScan = useCallback(async () => {
    try {
      const res = await fetch("/api/workspace/scan", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
      });
      if (!res.ok) {
        throw new Error(`scan ${res.status}`);
      }
      setScanStarted(true);
      pushToast({
        title: "Scan started",
        description: "Your first workspace scan is running.",
        tone: "success",
      });
    } catch {
      pushToast({
        title: "Scan failed",
        description: "Could not enqueue scan. Try again from Engineering.",
        tone: "danger",
      });
    }
  }, [pushToast]);

  const finish = useCallback(() => {
    markOnboardingCompleted();
    router.push("/engineering?mode=engineering");
  }, [router]);

  return (
    <div
      className="onboarding-wizard"
      data-motion="onboarding_ring"
      style={{ maxWidth: "40rem", margin: "0 auto", padding: "var(--space-4) 0" }}
    >
      <header style={{ marginBottom: "var(--space-4)" }}>
        <p className="text-muted" style={{ margin: 0, fontSize: "0.75rem", letterSpacing: "0.08em", textTransform: "uppercase" }}>
          Day-One setup · M023
        </p>
        <h1 className="text-xl font-bold" style={{ margin: "var(--space-2) 0 0" }}>
          Get value in fifteen minutes
        </h1>
      </header>

      <div
        role="progressbar"
        aria-valuenow={stepIndex + 1}
        aria-valuemin={1}
        aria-valuemax={STEPS.length}
        aria-label="Onboarding progress"
        style={{ display: "flex", gap: "0.5rem", marginBottom: "var(--space-4)" }}
      >
        {STEPS.map((item, index) => (
          <div
            key={item.id}
            style={{
              flex: 1,
              height: "4px",
              borderRadius: "999px",
              background:
                index <= stepIndex
                  ? "var(--accent-primary, var(--color-accent))"
                  : "var(--border-subtle, rgba(255,255,255,0.12))",
            }}
          />
        ))}
      </div>

      <Card>
        <div style={{ padding: "var(--space-4)" }}>
          <h2 style={{ margin: 0, fontSize: "1.125rem" }}>{step.title}</h2>
        <p className="text-muted" style={{ marginTop: "var(--space-2)", lineHeight: 1.5 }}>
          {step.body}
        </p>

        {step.id === "connect" ? (
          <p style={{ marginTop: "var(--space-3)" }}>
            <Link href="/settings" className="workspace-topbar-meta-action">
              Open workspace settings
            </Link>
          </p>
        ) : null}

        {step.id === "scan" ? (
          <div style={{ marginTop: "var(--space-3)", display: "flex", gap: "var(--space-2)", alignItems: "center" }}>
            <Button type="button" variant="primary" onClick={() => void startScan()} disabled={scanStarted}>
              {scanStarted ? "Scan running…" : "Start first scan"}
            </Button>
            {scanStarted ? (
              <span className="text-muted" style={{ fontSize: "0.875rem" }} data-motion="scan_complete">
                Watch progress in the header.
              </span>
            ) : null}
          </div>
        ) : null}

        {step.id === "explore" ? (
          <ul className="text-muted" style={{ marginTop: "var(--space-3)", paddingLeft: "1.25rem", lineHeight: 1.6 }}>
            <li>
              <Link href="/engineering?mode=engineering">Engineering dashboard</Link> — findings and decision queue
            </li>
            <li>
              <Link href="/execution">Execution</Link> — fix with proof and approval gates
            </li>
            <li>
              <Link href="/knowledge">Knowledge</Link> — blueprints and passport when you publish
            </li>
          </ul>
        ) : null}
        </div>
      </Card>

      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          marginTop: "var(--space-4)",
          gap: "var(--space-2)",
        }}
      >
        <Button
          type="button"
          variant="ghost"
          disabled={stepIndex === 0}
          onClick={() => setStepIndex((value) => Math.max(0, value - 1))}
        >
          Back
        </Button>
        <div style={{ display: "flex", gap: "var(--space-2)" }}>
          {!isLast ? (
            <Button type="button" variant="primary" onClick={() => setStepIndex((value) => value + 1)}>
              Continue
            </Button>
          ) : (
            <Button type="button" variant="primary" onClick={finish}>
              Finish and open Engineering
            </Button>
          )}
          <Button type="button" variant="ghost" onClick={finish}>
            Skip for now
          </Button>
        </div>
      </div>
    </div>
  );
}
