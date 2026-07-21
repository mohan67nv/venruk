"use client";

import { useQuery } from "@tanstack/react-query";

import { fetchKnowledgeBlueprint } from "@/lib/v1-api";

export function useKnowledgeBlueprintQuery(blueprintId: string | null) {
  return useQuery({
    queryKey: ["knowledge", "blueprint", blueprintId],
    queryFn: () => fetchKnowledgeBlueprint(blueprintId!),
    enabled: Boolean(blueprintId),
    staleTime: 30_000,
    retry: 1,
  });
}
