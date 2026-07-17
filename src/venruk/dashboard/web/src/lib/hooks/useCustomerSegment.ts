import { useQuery } from "@tanstack/react-query";
import { useMemo } from "react";

import {
  buildSegmentPolicy,
  type CustomerSegment,
  type SegmentPolicy,
  type SegmentSignals,
} from "@/lib/customer-segment";
import { v1Headers } from "@/lib/v1-api";

interface SegmentResponse {
  segment: CustomerSegment;
  signals: SegmentSignals;
}

async function fetchCustomerSegment(): Promise<SegmentResponse> {
  const res = await fetch("/v1/api/workspace/segment", { headers: v1Headers() });
  if (!res.ok) {
    throw new Error(`workspace segment ${res.status}`);
  }
  const data = (await res.json()) as SegmentResponse & { status?: string };
  return {
    segment: data.segment ?? "solo",
    signals: data.signals ?? {
      repo_count: 1,
      team_count: 0,
      tenant_id: "default",
      tier: "community",
      fleet_enabled: false,
      org_tenant: false,
    },
  };
}

export function useCustomerSegment() {
  const query = useQuery({
    queryKey: ["workspace", "segment"],
    queryFn: fetchCustomerSegment,
    staleTime: 60_000,
  });

  const policy: SegmentPolicy = useMemo(
    () => buildSegmentPolicy(query.data?.segment ?? "solo"),
    [query.data?.segment],
  );

  return {
    segment: query.data?.segment ?? "solo",
    signals: query.data?.signals,
    policy,
    isLoading: query.isLoading,
    isError: query.isError,
    error: query.error,
    refetch: query.refetch,
  };
}
