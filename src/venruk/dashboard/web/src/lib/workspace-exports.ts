import { v1Headers } from "@/lib/v1-api";

export type WorkspaceExportFormat = "pdf" | "html" | "sarif";

const EXPORT_FILENAMES: Record<WorkspaceExportFormat, string> = {
  pdf: "venruk-report.pdf",
  html: "venruk-report.html",
  sarif: "venruk-report.sarif.json",
};

const EXPORT_MIME: Record<WorkspaceExportFormat, string> = {
  pdf: "application/pdf",
  html: "text/html",
  sarif: "application/sarif+json",
};

export async function downloadWorkspaceExport(
  format: WorkspaceExportFormat,
  profile = "developer",
): Promise<void> {
  const params = new URLSearchParams({ fmt: format, profile });
  const res = await fetch(`/v1/api/workspace/report/export?${params.toString()}`, {
    headers: v1Headers(),
  });
  if (!res.ok) {
    throw new Error(`export ${format} failed (${res.status})`);
  }

  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = EXPORT_FILENAMES[format];
  anchor.click();
  URL.revokeObjectURL(url);
}

export function exportFormatLabel(format: WorkspaceExportFormat): string {
  return format.toUpperCase();
}

export { EXPORT_MIME };
