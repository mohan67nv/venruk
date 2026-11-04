"use client";

import { useRouter, useSearchParams } from "next/navigation";
import React, { useMemo } from "react";

import type { FindingDetail } from "@/components/FindingDetailDrawer";
import FindingDetailContent from "@/components/findings/FindingDetailContent";
import { parseFindingDetailId } from "@/lib/finding-detail-url";
import { buildExecutionBridgeUrl } from "@/lib/execution-bridge";
import { useFindingDetailQuery } from "@/lib/hooks/useFindingDetailQuery";
import Card from "@/vds/primitives/Card";
import EmptyState from "@/vds/primitives/EmptyState";

function payloadToFindingDetail(payload: Record<string, unknown>): FindingDetail {
  const evidence = payload.evidence;
  return {
    id: String(payload.finding_id ?? payload.id ?? ""),
    title: String(payload.title ?? "Finding"),
    severity: payload.severity ? String(payload.severity) : undefined,
    body: payload.body ? String(payload.body) : undefined,
    filePath: payload.file_path ? String(payload.file_path) : undefined,
    lineNumber: typeof payload.line_number === "number" ? payload.line_number : undefined,
    remediation: payload.remediation ? String(payload.remediation) : undefined,
    evidence: Array.isArray(evidence) ? evidence.map(String) : [],
  };
}

/** M019 full page — `/findings/detail?id=` (static-export path for `/findings/:id`). */
export default function FindingDetailPagePanel() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const findingId = useMemo(() => parseFindingDetailId(searchParams), [searchParams]);
  const query = useFindingDetailQuery(findingId);

  if (!findingId) {
    return (
      <EmptyState
        title="Finding not specified"
        description="Open a finding from the Decision Queue or append ?id=FINDING_ID to this URL."
      />
    );
  }

  if (query.isLoading) {
    return (
      <Card>
        <p className="text-muted" style={{ margin: 0, padding: "var(--space-3)" }}>
          Loading finding…
        </p>
      </Card>
    );
  }

  if (query.isError || !query.data?.finding) {
    return (
      <EmptyState
        title="Finding not found"
        description={`No workspace finding matches id "${findingId}". Run a scan and try again from Engineering.`}
      />
    );
  }

  const finding = payloadToFindingDetail(query.data.finding as Record<string, unknown>);

  return (
    <div style={{ maxWidth: "48rem", display: "grid", gap: "var(--space-3)" }}>
      <nav className="text-muted" style={{ fontSize: "0.8125rem" }}>
        <a href="/engineering?mode=engineering">Engineering</a>
        <span aria-hidden="true"> / </span>
        <span>Finding detail</span>
      </nav>
      <Card>
        <div style={{ padding: "var(--space-4)" }}>
          <FindingDetailContent
            finding={finding}
            variant="page"
            onExecuteFix={() => router.push(buildExecutionBridgeUrl({ findingId: finding.id }))}
          />
        </div>
      </Card>
    </div>
  );
}
