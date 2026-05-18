import { useQuery } from "@tanstack/react-query";

import {
  fetchWorkspaceDashboards,
  fetchWorkspaceReport,
  fetchWorkspaceView,
} from "@/lib/bff-fetch";
import type { Density, ReportProfile } from "@/lib/workspace-modes";
import type { ScanReport, TabRegistration, ViewDTO, ViewKind } from "@/lib/types";

export function useWorkspaceDashboards() {
  return useQuery({
    queryKey: ["workspace", "dashboards"],
    queryFn: async (): Promise<TabRegistration[]> => {
      const res = await fetchWorkspaceDashboards();
      if (!res.ok) {
        throw new Error("Failed to load workspace modes");
      }
      const data = (await res.json()) as { tabs?: TabRegistration[] };
      return data.tabs ?? [];
    },
  });
}

export function useWorkspaceView(
  viewKind: ViewKind,
  density: Density,
  enabled = true,
) {
  return useQuery({
    queryKey: ["workspace", "view", viewKind, density],
    queryFn: async (): Promise<ViewDTO | null> => {
      const res = await fetchWorkspaceView(viewKind, density);
      if (!res.ok) {
        throw new Error(`Failed to load view: ${viewKind}`);
      }
      const data = (await res.json()) as { view?: ViewDTO; status?: string; message?: string };
      if (data.status === "error") {
        throw new Error(data.message ?? `Unknown view kind: ${viewKind}`);
      }
      return data.view ?? null;
    },
    enabled,
  });
}

export function useWorkspaceReport(profile: ReportProfile, enabled = true) {
  return useQuery({
    queryKey: ["workspace", "report", profile],
    queryFn: async (): Promise<ScanReport | null> => {
      const res = await fetchWorkspaceReport(profile);
      if (!res.ok) {
        throw new Error("Failed to load ScanReport");
      }
      const data = (await res.json()) as { report?: ScanReport; status?: string };
      return data.report ?? null;
    },
    enabled,
  });
}
