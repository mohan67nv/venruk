import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useMemo, useState } from "react";

import { fetchWorkspaceMeta } from "@/lib/bff-fetch";
import { useWorkspaceView } from "@/lib/hooks/useWorkspaceQueries";
import type { Density } from "@/lib/types";
import { v1Headers } from "@/lib/v1-api";
import type { DataFreshness } from "@/vds/components/FreshnessBadge";

export interface WorkspaceTopbarContext {
  repoSlug: string;
  branch: string;
  gitCommit: string | null;
  healthStatus: string;
  lastScanAt: string | null;
  dataFreshness: DataFreshness | null;
  activePrUrl: string | null;
  activePrLabel: string | null;
  isLoading: boolean;
  isScanning: boolean;
  runScan: () => Promise<void>;
}

interface MetaResponse {
  repo_slug?: string;
  branch?: string;
  git_commit?: string | null;
  health_status?: string;
  last_scan_at?: string | null;
  active_pr_url?: string | null;
  active_pr_label?: string | null;
  data_freshness?: DataFreshness | null;
}

function widgetData(view: { widgets?: Array<Record<string, unknown>> } | null, id: string) {
  return view?.widgets?.find((w) => w.id === id) ?? null;
}

export function useWorkspaceTopbar(density: Density): WorkspaceTopbarContext {
  const queryClient = useQueryClient();
  const [isScanning, setIsScanning] = useState(false);

  const metaQuery = useQuery({
    queryKey: ["workspace", "meta"],
    queryFn: async (): Promise<MetaResponse> => {
      const res = await fetchWorkspaceMeta();
      if (!res.ok) {
        throw new Error(`meta ${res.status}`);
      }
      return (await res.json()) as MetaResponse;
    },
    staleTime: 30_000,
    refetchInterval: 60_000,
    retry: 1,
  });

  const viewQuery = useWorkspaceView("engineering", density);

  const context = useMemo(() => {
    const brief = widgetData(viewQuery.data ?? null, "engineering-brief") as {
      repo_id?: string;
      health_status?: string;
    } | null;
    const strip = widgetData(viewQuery.data ?? null, "indicator-strip") as {
      indicators?: Array<{ name?: string; value?: string }>;
    } | null;
    const release = strip?.indicators?.find((i) => i.name === "Release readiness");

    const meta = metaQuery.data;
    const repoSlug = meta?.repo_slug || brief?.repo_id || "venruk";
    const branch = meta?.branch || "main";
    const healthStatus =
      brief?.health_status || meta?.health_status || release?.value || "unknown";

    return {
      repoSlug,
      branch,
      gitCommit: meta?.git_commit ?? null,
      healthStatus,
      lastScanAt: meta?.last_scan_at ?? null,
      dataFreshness: meta?.data_freshness ?? null,
      activePrUrl: meta?.active_pr_url ?? null,
      activePrLabel: meta?.active_pr_label ?? null,
    };
  }, [metaQuery.data, viewQuery.data]);

  const runScan = async () => {
    setIsScanning(true);
    try {
      await fetch("/api/workspace/scan", { method: "POST", headers: v1Headers(density) });
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: ["workspace", "meta"] }),
        queryClient.invalidateQueries({ queryKey: ["workspace", "view"] }),
      ]);
    } finally {
      setIsScanning(false);
    }
  };

  return {
    ...context,
    isLoading: metaQuery.isLoading && viewQuery.isLoading,
    isScanning,
    runScan,
  };
}
