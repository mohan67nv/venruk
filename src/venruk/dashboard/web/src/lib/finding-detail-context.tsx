"use client";

import React, { createContext, useCallback, useContext, useMemo, useState } from "react";
import { useRouter } from "next/navigation";

import FindingDetailDrawer, { type FindingDetail } from "@/components/FindingDetailDrawer";
import type { ComparativeDecision, DecisionItem } from "@/lib/dtos/batch-a";
import { buildExecutionBridgeUrl } from "@/lib/execution-bridge";

export type { FindingDetail };

type FindingDetailContextValue = {
  openFinding: (finding: FindingDetail) => void;
  closeFinding: () => void;
};

const FindingDetailContext = createContext<FindingDetailContextValue | null>(null);

export function decisionToFindingDetail(decision: ComparativeDecision): FindingDetail {
  const fixOption = decision.options.find((option) => option.recommended) ?? decision.options[0];
  return {
    id: decision.finding_id ?? decision.decision_id,
    title: decision.title,
    severity: decision.severity,
    body: fixOption?.impact ?? fixOption?.risk,
    filePath: decision.file_path,
    lineNumber: decision.line_number,
    remediation: decision.command,
    evidence: fixOption?.evidence ?? [],
  };
}

export function decisionItemToFindingDetail(item: DecisionItem, index: number): FindingDetail {
  return {
    id: `decision-item-${index}`,
    title: item.title,
    severity: item.severity,
    body: item.rationale,
    remediation: item.command,
    evidence: item.command ? [`Suggested command: ${item.command}`] : [],
  };
}

export function FindingDetailProvider({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const [finding, setFinding] = useState<FindingDetail | null>(null);

  const openFinding = useCallback((next: FindingDetail) => {
    setFinding(next);
  }, []);

  const closeFinding = useCallback(() => {
    setFinding(null);
  }, []);

  const openExecutionForFinding = useCallback(
    (findingId: string) => {
      setFinding(null);
      router.push(buildExecutionBridgeUrl({ findingId }));
    },
    [router],
  );

  const value = useMemo(
    () => ({
      openFinding,
      closeFinding,
    }),
    [openFinding, closeFinding],
  );

  return (
    <FindingDetailContext.Provider value={value}>
      {children}
      <FindingDetailDrawer
        open={Boolean(finding)}
        finding={finding}
        onClose={closeFinding}
        onExecuteFix={finding?.id ? () => openExecutionForFinding(finding.id) : undefined}
      />
    </FindingDetailContext.Provider>
  );
}

export function useFindingDetail(): FindingDetailContextValue {
  const ctx = useContext(FindingDetailContext);
  if (!ctx) {
    throw new Error("useFindingDetail must be used within FindingDetailProvider");
  }
  return ctx;
}

export function useFindingDetailOptional(): FindingDetailContextValue | null {
  return useContext(FindingDetailContext);
}
