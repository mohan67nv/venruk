"use client";

import React, { useEffect } from "react";

import SeverityBadge from "@/vds/components/SeverityBadge";

export interface FindingDetail {
  id: string;
  title: string;
  severity?: string;
  body?: string;
  filePath?: string;
  lineNumber?: number;
  remediation?: string;
  evidence?: string[];
}

interface FindingDetailDrawerProps {
  open: boolean;
  finding: FindingDetail | null;
  onClose: () => void;
  onExecuteFix?: () => void;
}

export default function FindingDetailDrawer({
  open,
  finding,
  onClose,
  onExecuteFix,
}: FindingDetailDrawerProps) {
  useEffect(() => {
    if (!open) {
      return undefined;
    }
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        onClose();
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [onClose, open]);

  if (!open || !finding) {
    return null;
  }

  return (
    <aside
      role="dialog"
      aria-label="Finding details"
      style={{
        position: "fixed",
        top: 0,
        right: 0,
        width: "min(26rem, 96vw)",
        height: "100vh",
        zIndex: 55,
        borderLeft: "1px solid var(--border-subtle, rgba(255,255,255,0.12))",
        background: "var(--surface-elevated, var(--bg-elevated, #1a1a22))",
        boxShadow: "var(--shadow-lg, 0 12px 40px rgba(0,0,0,0.35))",
        padding: "1rem",
        overflow: "auto",
      }}
    >
      <div style={{ display: "flex", justifyContent: "space-between", gap: "0.5rem", marginBottom: "0.75rem" }}>
        <div>
          <h2 style={{ margin: 0, fontSize: "1rem" }}>{finding.title}</h2>
          {finding.severity ? <SeverityBadge severity={finding.severity} /> : null}
        </div>
        <button type="button" className="workspace-topbar-meta-action" onClick={onClose} aria-label="Close finding details">
          ✕
        </button>
      </div>

      {finding.filePath ? (
        <p className="text-muted" style={{ fontSize: "0.75rem", margin: "0 0 0.75rem" }}>
          {finding.filePath}
          {finding.lineNumber ? `:${finding.lineNumber}` : ""}
        </p>
      ) : null}

      {finding.body ? (
        <p style={{ fontSize: "0.875rem", lineHeight: 1.5 }}>{finding.body}</p>
      ) : null}

      {finding.evidence && finding.evidence.length > 0 ? (
        <section style={{ marginTop: "1rem" }}>
          <h3 style={{ fontSize: "0.8125rem", margin: "0 0 0.35rem" }}>Evidence</h3>
          <ul style={{ margin: 0, paddingLeft: "1.1rem", fontSize: "0.75rem" }}>
            {finding.evidence.map((line) => (
              <li key={line}>{line}</li>
            ))}
          </ul>
        </section>
      ) : null}

      {finding.remediation ? (
        <section style={{ marginTop: "1rem" }}>
          <h3 style={{ fontSize: "0.8125rem", margin: "0 0 0.35rem" }}>Remediation</h3>
          <p style={{ fontSize: "0.8125rem", lineHeight: 1.45 }}>{finding.remediation}</p>
        </section>
      ) : null}

      {onExecuteFix ? (
        <button
          type="button"
          className="decision-action-btn"
          style={{ marginTop: "1rem", width: "100%" }}
          onClick={onExecuteFix}
        >
          Execute fix in Execution workspace →
        </button>
      ) : null}
    </aside>
  );
}
