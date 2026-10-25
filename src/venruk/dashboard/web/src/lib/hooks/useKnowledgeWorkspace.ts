import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { v1Headers } from "@/lib/v1-api";

export interface KnowledgeBlueprintSummary {
  blueprint_id: string;
  kind: string;
  title: string;
  generated_at?: string;
  version?: number;
}

export interface KnowledgeObjectSummary {
  object_id: string;
  type: string;
  title?: string;
  stale?: boolean;
}

export interface KnowledgeCoverageMetrics {
  object_coverage_pct?: number;
  types_covered?: number;
  types_expected?: number;
  blueprint_count?: number;
  report_count?: number;
  freshness_pct?: number;
  program_ready?: boolean;
}

export interface KnowledgePassportSummary {
  repo_id?: string;
  health?: Record<string, unknown>;
  risk?: Record<string, unknown>;
  stack?: string[];
  generated_at?: string;
}

export interface KnowledgeWorkspacePayload {
  enabled: boolean;
  passport: KnowledgePassportSummary | null;
  passport_completeness_pct: number;
  blueprints: KnowledgeBlueprintSummary[];
  coverage: KnowledgeCoverageMetrics;
  object_count: number;
  recent_objects: KnowledgeObjectSummary[];
}

async function fetchKnowledgeWorkspace(): Promise<KnowledgeWorkspacePayload> {
  const res = await fetch("/v1/api/workspace/knowledge", { headers: v1Headers() });
  if (!res.ok) {
    throw new Error(`knowledge workspace ${res.status}`);
  }
  const data = (await res.json()) as KnowledgeWorkspacePayload & { status?: string };
  return {
    enabled: data.enabled ?? true,
    passport: data.passport ?? null,
    passport_completeness_pct: data.passport_completeness_pct ?? 0,
    blueprints: data.blueprints ?? [],
    coverage: data.coverage ?? {},
    object_count: data.object_count ?? 0,
    recent_objects: data.recent_objects ?? [],
  };
}

export function useKnowledgeWorkspace() {
  const queryClient = useQueryClient();

  const homeQuery = useQuery({
    queryKey: ["knowledge", "workspace", "home"],
    queryFn: fetchKnowledgeWorkspace,
    staleTime: 30_000,
  });

  const onboardMutation = useMutation({
    mutationFn: async () => {
      const res = await fetch("/v1/api/product/knowledge/onboard", {
        method: "POST",
        headers: v1Headers(),
      });
      if (!res.ok) {
        throw new Error(`knowledge onboard ${res.status}`);
      }
      return res.json();
    },
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["knowledge", "workspace", "home"] });
    },
  });

  const blueprintMutation = useMutation({
    mutationFn: async (kind: string) => {
      const res = await fetch("/v1/api/product/knowledge/blueprints", {
        method: "POST",
        headers: { "Content-Type": "application/json", ...v1Headers() },
        body: JSON.stringify({ kind }),
      });
      if (!res.ok) {
        throw new Error(`knowledge blueprint ${res.status}`);
      }
      return res.json();
    },
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["knowledge", "workspace", "home"] });
    },
  });

  const syncMutation = useMutation({
    mutationFn: async () => {
      const res = await fetch("/v1/api/product/knowledge/sync", {
        method: "POST",
        headers: { "Content-Type": "application/json", ...v1Headers() },
        body: JSON.stringify({ force: false }),
      });
      if (!res.ok) {
        throw new Error(`knowledge sync ${res.status}`);
      }
      return res.json();
    },
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["knowledge", "workspace", "home"] });
    },
  });

  return {
    data: homeQuery.data,
    isLoading: homeQuery.isLoading,
    isError: homeQuery.isError,
    error: homeQuery.error,
    refetch: homeQuery.refetch,
    onboard: onboardMutation,
    generateBlueprint: blueprintMutation,
    syncDocs: syncMutation,
  };
}
