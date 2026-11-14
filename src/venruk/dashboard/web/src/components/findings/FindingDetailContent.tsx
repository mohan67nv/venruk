"use client";

import Link from "next/link";
import React from "react";

import type { FindingDetail } from "@/components/FindingDetailDrawer";
import { buildFindingDetailUrl } from "@/lib/finding-detail-url";
import SeverityBadge from "@/vds/components/SeverityBadge";
import Button from "@/vds/primitives/Button";

interface FindingDetailContentProps {
  finding: FindingDetail;
  variant?: "drawer" | "page";
  onExecuteFix?: () => void;
  onClose?: () => void;
}

/** Shared M019 body — drawer (P-03) and full page (K-13). */
export default function FindingDetailContent({
  finding,
  variant = "drawer",
  onExecuteFix,
  onClose,
}: FindingDetailContentProps) {
  const isPage = variant === "page";

  return (
    <>
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          gap: "0.75rem",
          marginBottom: "0.75rem",
          alignItems: "flex-start",
        }}
      >
        <div>
          {isPage ? (
            <p className="text-muted" style={{ margin: 0, fontSize: "0.75rem", letterSpacing: "0.08em", textTransform: "uppercase" }}>
              M019 · K-13
            </p>
          ) : null}
          <h2 style={{ margin: isPage ? "0.35rem 0 0" : 0, fontSize: isPage ? "1.25rem" : "1rem" }}>
            {finding.title}
          </h2>
          <div style={{ marginTop: "0.35rem", display: "flex", gap: "0.5rem", flexWrap: "wrap", alignItems: "center" }}>
            {finding.severity ? <SeverityBadge severity={finding.severity} /> : null}
            <span className="text-muted" style={{ fontSize: "0.75rem" }}>
              {finding.id}
            </span>
          </div>
        </div>
        <div style={{ display: "flex", gap: "0.35rem", flexShrink: 0 }}>
          {!isPage ? (
            <Link href={buildFindingDetailUrl(finding.id)} className="workspace-topbar-meta-action" style={{ fontSize: "0.75rem" }}>
              Full page
            </Link>
          ) : null}
          {onClose ? (
            <button type="button" className="workspace-topbar-meta-action" onClick={onClose} aria-label="Close finding details">
              ✕
            </button>
          ) : null}
        </div>
      </div>

      {finding.filePath ? (
        <p className="text-muted" style={{ fontSize: "0.75rem", margin: "0 0 0.75rem" }}>
          {finding.filePath}
          {finding.lineNumber ? `:${finding.lineNumber}` : ""}
        </p>
      ) : null}

      {finding.body ? (
        <p style={{ fontSize: "0.875rem", lineHeight: 1.5, whiteSpace: "pre-wrap" }}>{finding.body}</p>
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
          <p style={{ fontSize: "0.8125rem", lineHeight: 1.45, whiteSpace: "pre-wrap" }}>{finding.remediation}</p>
        </section>
      ) : null}

      {onExecuteFix ? (
        <Button type="button" variant="primary" style={{ marginTop: "1rem", width: isPage ? "auto" : "100%" }} onClick={onExecuteFix}>
          Execute fix in Execution workspace →
        </Button>
      ) : null}
    </>
  );
}
