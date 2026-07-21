"use client";

import { useQuery } from "@tanstack/react-query";

import { fetchWorkspaceFinding } from "@/lib/v1-api";

export function useFindingDetailQuery(findingId: string | null) {
  return useQuery({
    queryKey: ["workspace", "finding", findingId],
    queryFn: () => fetchWorkspaceFinding(findingId!),
    enabled: Boolean(findingId),
    staleTime: 30_000,
    retry: 1,
  });
}
