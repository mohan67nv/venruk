import { useQuery } from "@tanstack/react-query";

import { v1Headers } from "@/lib/v1-api";

export interface PlatformOpsHealth {
  status: string;
  health: {
    status: string;
    availability_pct: number;
    enterprise_sla_met: boolean;
    error_budget_remaining_pct: number;
  };
  worker: {
    worker_mode: string;
    queue_depth: number | null;
    pending: number | null;
    dlq_count: number;
  };
  max_job_attempts: number;
}

async function fetchPlatformOpsHealth(): Promise<PlatformOpsHealth> {
  const res = await fetch("/v1/api/platform/ops/health", { headers: v1Headers() });
  if (!res.ok) {
    throw new Error(`platform ops health ${res.status}`);
  }
  return (await res.json()) as PlatformOpsHealth;
}

export function usePlatformOpsHealth() {
  return useQuery({
    queryKey: ["platform", "ops", "health"],
    queryFn: fetchPlatformOpsHealth,
    staleTime: 15_000,
    retry: 1,
  });
}
