import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { v1Headers } from "@/lib/v1-api";

export type ReportAudience = "all" | "engineering" | "leadership" | "compliance";

export interface OrganizationReportTemplate {
  id: string;
  title: string;
  description: string;
  profile: string;
  formats: string[];
  audience: string;
  card_style: string;
}

export interface ReportScheduleEntry {
  schedule_id: string;
  report_id: string;
  report_title: string;
  cadence: string;
  fmt: string;
  recipients: string[];
  created_at: string;
  enabled: boolean;
}

async function fetchReportCatalog(): Promise<OrganizationReportTemplate[]> {
  const res = await fetch("/v1/api/reports/export", { headers: v1Headers() });
  if (res.status === 403) {
    throw new Error("Reports require Team tier or higher.");
  }
  if (!res.ok) {
    throw new Error(`reports catalog ${res.status}`);
  }
  const data = (await res.json()) as { reports?: OrganizationReportTemplate[] };
  return data.reports ?? [];
}

async function fetchReportSchedules(): Promise<ReportScheduleEntry[]> {
  const res = await fetch("/v1/api/reports/schedule", { headers: v1Headers() });
  if (!res.ok) {
    return [];
  }
  const data = (await res.json()) as { schedules?: ReportScheduleEntry[] };
  return data.schedules ?? [];
}

export function useOrganizationReports() {
  const queryClient = useQueryClient();

  const catalogQuery = useQuery({
    queryKey: ["organization", "reports", "catalog"],
    queryFn: fetchReportCatalog,
    staleTime: 120_000,
  });

  const schedulesQuery = useQuery({
    queryKey: ["organization", "reports", "schedules"],
    queryFn: fetchReportSchedules,
    staleTime: 30_000,
  });

  const createSchedule = useMutation({
    mutationFn: async (payload: {
      report_id: string;
      cadence: string;
      fmt: string;
      recipients: string[];
    }) => {
      const res = await fetch("/v1/api/reports/schedule", {
        method: "POST",
        headers: { "Content-Type": "application/json", ...v1Headers() },
        body: JSON.stringify(payload),
      });
      if (!res.ok) {
        throw new Error(`schedule ${res.status}`);
      }
      return (await res.json()) as { schedule: ReportScheduleEntry };
    },
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["organization", "reports", "schedules"] });
    },
  });

  return {
    reports: catalogQuery.data ?? [],
    schedules: schedulesQuery.data ?? [],
    isLoading: catalogQuery.isLoading,
    isError: catalogQuery.isError,
    error: catalogQuery.error,
    refetch: catalogQuery.refetch,
    createSchedule,
  };
}

export function reportExportUrl(reportId: string, fmt: string): string {
  const params = new URLSearchParams({ report_id: reportId, fmt });
  return `/v1/api/reports/export?${params.toString()}`;
}

export function filterReportsByAudience(
  reports: OrganizationReportTemplate[],
  audience: ReportAudience,
): OrganizationReportTemplate[] {
  if (audience === "all") {
    return reports;
  }
  return reports.filter((report) => report.audience === audience);
}
