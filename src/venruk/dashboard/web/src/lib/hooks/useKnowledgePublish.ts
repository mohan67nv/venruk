"use client";

import { useMutation, useQueryClient } from "@tanstack/react-query";

import { publishKnowledgeArtifact } from "@/lib/v1-api";

export function useKnowledgePublish() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: publishKnowledgeArtifact,
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["knowledge"] });
    },
  });
}
