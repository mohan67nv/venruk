export type WidgetType =
  | "kpi"
  | "trend"
  | "chart"
  | "risk"
  | "summary"
  | "table"
  | "timeline"
  | "recommendation";

export interface WidgetDTO {
  type: WidgetType | string;
  id?: string;
  [key: string]: unknown;
}

export interface ViewDTO {
  kind: string;
  title: string;
  density?: string;
  widgets: WidgetDTO[];
}

/** Must stay aligned with ViewKind in src/venruk/projections/models.py */
export const VIEW_KINDS = [
  "executive",
  "engineering",
  "security",
  "platform",
  "fleet",
  "repository",
  "trends",
  "compliance",
  "policy",
  "pull_request",
] as const;

export type ViewKind = (typeof VIEW_KINDS)[number];

export function isViewKind(value: string): value is ViewKind {
  return (VIEW_KINDS as readonly string[]).includes(value);
}

export interface TabRegistration {
  id: string;
  label: string;
  view_kind: string;
}

export interface ScanReportSummary {
  grade?: string;
  overall_score?: number;
  finding_count?: number;
  critical_count?: number;
  high_count?: number;
}

export interface ScanReport {
  schema_version: string;
  profile: string;
  snapshot_id: string;
  summary: ScanReportSummary;
}
