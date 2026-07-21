"use client";

import React, { useEffect } from "react";

import FindingDetailContent from "@/components/findings/FindingDetailContent";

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
      <FindingDetailContent
        finding={finding}
        variant="drawer"
        onClose={onClose}
        onExecuteFix={onExecuteFix}
      />
    </aside>
  );
}
