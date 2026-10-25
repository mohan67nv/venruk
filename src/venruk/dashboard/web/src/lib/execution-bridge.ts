/** P-04 Wave 2 — Engineering → Execution deep-link helpers. */

export function buildExecutionBridgeUrl(options: {
  findingId?: string;
  remediationId?: string;
}): string {
  const params = new URLSearchParams();
  if (options.findingId) {
    params.set("finding_id", options.findingId);
  }
  if (options.remediationId) {
    params.set("remediation_id", options.remediationId);
  }
  const query = params.toString();
  return query ? `/execution?${query}` : "/execution";
}

export function parseExecutionBridgeParams(searchParams: URLSearchParams): {
  findingId: string | null;
  remediationId: string | null;
} {
  return {
    findingId: searchParams.get("finding_id"),
    remediationId: searchParams.get("remediation_id"),
  };
}
