import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import {
  approveRemediation,
  fetchRemediationQueue,
  generateFixForFinding,
  rejectRemediation,
  validateRemediation,
  type RemediationRecord,
  type ValidationResult,
} from "@/lib/execution-api";
import { useWorkspaceAuth } from "@/lib/workspace-auth";

export function useRemediationQueue(options?: { pollWhileActive?: boolean }) {
  return useQuery({
    queryKey: ["execution", "remediation", "queue"],
    queryFn: async () => {
      const data = await fetchRemediationQueue();
      return data.queue ?? [];
    },
    refetchInterval: options?.pollWhileActive ? 5_000 : false,
  });
}

export function useRemediationValidation(remediationId: string | null) {
  return useQuery({
    queryKey: ["execution", "validation", remediationId],
    queryFn: async () => {
      if (!remediationId) {
        return null;
      }
      return validateRemediation(remediationId);
    },
    enabled: Boolean(remediationId),
    staleTime: 30_000,
  });
}

export function useRemediationActions() {
  const queryClient = useQueryClient();
  const auth = useWorkspaceAuth();
  const actor = auth.subject;

  const invalidate = () => {
    void queryClient.invalidateQueries({ queryKey: ["execution", "remediation"] });
    void queryClient.invalidateQueries({ queryKey: ["execution", "validation"] });
  };

  const approve = useMutation({
    mutationFn: (remediationId: string) => approveRemediation(remediationId, actor),
    onSuccess: invalidate,
  });

  const reject = useMutation({
    mutationFn: ({ remediationId, reason }: { remediationId: string; reason: string }) =>
      rejectRemediation(remediationId, actor, reason),
    onSuccess: invalidate,
  });

  const generate = useMutation({
    mutationFn: (findingId: string) => generateFixForFinding(findingId),
    onSuccess: invalidate,
  });

  return { approve, reject, generate };
}

export type { RemediationRecord, ValidationResult };
