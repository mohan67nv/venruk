import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { v1Headers } from "@/lib/v1-api";

export interface GovernancePolicyRecord {
  policy_id: string;
  scope: { org_id: string; repo_id?: string | null };
  rule: {
    rule_id: string;
    description: string;
    block_reachable_critical?: boolean;
    max_stale_days?: number | null;
  };
  enabled: boolean;
}

interface PoliciesResponse {
  status: string;
  policies: GovernancePolicyRecord[];
}

interface PolicyTestResponse {
  status: string;
  verdict: string;
  evaluations: Array<{ verdict: string; rule_id: string; message: string }>;
}

async function fetchPolicies(): Promise<PoliciesResponse> {
  const res = await fetch("/v1/api/governance/policies", { headers: v1Headers() });
  if (!res.ok) {
    throw new Error(`governance policies ${res.status}`);
  }
  return (await res.json()) as PoliciesResponse;
}

export function useGovernancePolicies() {
  const queryClient = useQueryClient();
  const query = useQuery({
    queryKey: ["governance", "policies"],
    queryFn: fetchPolicies,
    staleTime: 20_000,
    retry: 1,
  });

  const createPolicy = useMutation({
    mutationFn: async (payload: {
      rule_id: string;
      description: string;
      block_reachable_critical?: boolean;
      max_stale_days?: number | null;
      repo_id?: string | null;
    }) => {
      const res = await fetch("/v1/api/governance/policies", {
        method: "POST",
        headers: { ...v1Headers(), "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      if (!res.ok) {
        throw new Error(`create policy ${res.status}`);
      }
      return res.json();
    },
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["governance", "policies"] });
    },
  });

  const testPolicy = useMutation({
    mutationFn: async (payload: {
      repo_id?: string | null;
      scan?: Record<string, unknown>;
      rule?: Record<string, unknown>;
    }) => {
      const res = await fetch("/v1/api/governance/policies/test", {
        method: "POST",
        headers: { ...v1Headers(), "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      if (!res.ok) {
        throw new Error(`test policy ${res.status}`);
      }
      return (await res.json()) as PolicyTestResponse;
    },
  });

  return {
    policies: query.data?.policies ?? [],
    isLoading: query.isLoading,
    isError: query.isError,
    createPolicy,
    testPolicy,
  };
}
