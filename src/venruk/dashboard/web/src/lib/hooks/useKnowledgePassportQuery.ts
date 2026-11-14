"use client";

import { useQuery } from "@tanstack/react-query";

import { fetchKnowledgePassport } from "@/lib/v1-api";

export function useKnowledgePassportQuery(refresh = false) {
  return useQuery({
    queryKey: ["knowledge", "passport", refresh],
    queryFn: () => fetchKnowledgePassport(refresh),
    staleTime: 30_000,
    retry: 1,
  });
}
