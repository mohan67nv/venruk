import { v1Headers } from "@/lib/v1-api";
import { withWorkspaceScope } from "@/lib/workspace-repo-context";

export interface RemediationRecord {
  remediation_id: string;
  finding_id: string;
  state: string;
  attempts: number;
  fix_code: string;
  explanation: string;
  evidence_refs: string[];
  confidence: string;
  requires_human_review: boolean;
  approved_by?: string;
  rejected_by?: string;
  reject_reason?: string;
  pr_url?: string;
  created_at: string;
  updated_at: string;
  transitions?: Array<Record<string, unknown>>;
}

export interface ValidationResult {
  patch_id: string;
  compile: boolean;
  tests: boolean;
  security: boolean;
  architecture: boolean;
  benchmarks: boolean;
  regression: boolean;
  quality_gates: boolean;
  passed: boolean;
  details?: Record<string, unknown>;
  version?: string;
  overall?: number;
  recommended_action?: string;
}

export interface RemediationQueueResponse {
  status: string;
  queue: RemediationRecord[];
  next_cursor?: string | null;
}

export interface ValidateRemediationResponse {
  status: string;
  remediation_id: string;
  validation: ValidationResult;
  confidence?: {
    overall?: number;
    recommended_action?: string;
  };
}

function init(): RequestInit {
  return { headers: v1Headers() };
}

export async function fetchRemediationQueue(): Promise<RemediationQueueResponse> {
  const res = await fetch(withWorkspaceScope("/v1/api/remediation/queue"), init());
  if (!res.ok) {
    throw new Error(`Remediation queue failed (${res.status})`);
  }
  return (await res.json()) as RemediationQueueResponse;
}

export async function approveRemediation(remediationId: string, actor: string): Promise<RemediationRecord> {
  const res = await fetch(withWorkspaceScope(`/v1/api/remediation/${remediationId}/approve`), {
    method: "POST",
    headers: { "Content-Type": "application/json", ...v1Headers() },
    body: JSON.stringify({ actor }),
  });
  if (!res.ok) {
    throw new Error(`Approve failed (${res.status})`);
  }
  const data = (await res.json()) as { remediation: RemediationRecord };
  return data.remediation;
}

export async function rejectRemediation(
  remediationId: string,
  actor: string,
  reason: string,
): Promise<RemediationRecord> {
  const res = await fetch(withWorkspaceScope(`/v1/api/remediation/${remediationId}/reject`), {
    method: "POST",
    headers: { "Content-Type": "application/json", ...v1Headers() },
    body: JSON.stringify({ actor, reason }),
  });
  if (!res.ok) {
    throw new Error(`Reject failed (${res.status})`);
  }
  const data = (await res.json()) as { remediation: RemediationRecord };
  return data.remediation;
}

export async function validateRemediation(remediationId: string): Promise<ValidationResult> {
  const res = await fetch(withWorkspaceScope(`/v1/api/remediation/${remediationId}/validate`), {
    method: "POST",
    headers: { "Content-Type": "application/json", ...v1Headers() },
    body: JSON.stringify({}),
  });
  if (!res.ok) {
    throw new Error(`Validation failed (${res.status})`);
  }
  const data = (await res.json()) as ValidateRemediationResponse;
  return {
    ...data.validation,
    overall: data.confidence?.overall,
    recommended_action: data.confidence?.recommended_action,
  };
}

export async function generateFixForFinding(findingId: string): Promise<RemediationRecord> {
  const res = await fetch(withWorkspaceScope("/v1/api/product/fix/generate"), {
    method: "POST",
    headers: { "Content-Type": "application/json", ...v1Headers() },
    body: JSON.stringify({ finding_id: findingId }),
  });
  if (!res.ok) {
    throw new Error(`Fix generation failed (${res.status})`);
  }
  const data = (await res.json()) as { remediation: RemediationRecord };
  return data.remediation;
}
