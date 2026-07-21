import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { v1Headers } from "@/lib/v1-api";

export interface SuppressionRecord {
  suppression_id: string;
  scope: { org_id: string; repo_id?: string | null };
  rule_id: string;
  reason: string;
  created_by: string;
  expires_at?: string | null;
  created_at: string;
  active: boolean;
}

interface SuppressionsResponse {
  status: string;
  suppressions: SuppressionRecord[];
}

async function fetchSuppressions(): Promise<SuppressionsResponse> {
  const res = await fetch("/v1/api/governance/suppressions", { headers: v1Headers() });
  if (!res.ok) {
    throw new Error(`governance suppressions ${res.status}`);
  }
  return (await res.json()) as SuppressionsResponse;
}

export function useGovernanceSuppressions() {
  const queryClient = useQueryClient();
  const query = useQuery({
    queryKey: ["governance", "suppressions"],
    queryFn: fetchSuppressions,
    staleTime: 20_000,
    retry: 1,
  });

  const createSuppression = useMutation({
    mutationFn: async (payload: {
      rule_id: string;
      reason: string;
      repo_id?: string | null;
      expires_at?: string | null;
    }) => {
      const res = await fetch("/v1/api/governance/suppressions", {
        method: "POST",
        headers: { ...v1Headers(), "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      if (!res.ok) {
        throw new Error(`create suppression ${res.status}`);
      }
      return res.json();
    },
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["governance", "suppressions"] });
    },
  });

  const deleteSuppression = useMutation({
    mutationFn: async (suppressionId: string) => {
      const res = await fetch(`/v1/api/governance/suppressions/${encodeURIComponent(suppressionId)}`, {
        method: "DELETE",
        headers: v1Headers(),
      });
      if (!res.ok) {
        throw new Error(`delete suppression ${res.status}`);
      }
      return res.json();
    },
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["governance", "suppressions"] });
    },
  });

  return {
    suppressions: query.data?.suppressions ?? [],
    isLoading: query.isLoading,
    isError: query.isError,
    createSuppression,
    deleteSuppression,
  };
}
