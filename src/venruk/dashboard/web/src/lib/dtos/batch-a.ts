import type { WorkspaceWidgetProps } from "@/lib/types";

export interface DecisionItem {
  title: string;
  priority: string;
  effort_band?: string;
  confidence?: number;
  severity?: string;
  rationale?: string;
  command?: string;
}

export interface DecisionOption {
  option_id: string;
  label: string;
  title: string;
  impact: string;
  risk: string;
  cost: string;
  delay: string;
  confidence: number;
  evidence: string[];
  recommended?: boolean;
  explainability_id?: string;
}

export interface ComparativeDecision {
  decision_id: string;
  title: string;
  severity?: string;
  finding_id?: string;
  recommendation_id?: string;
  options: DecisionOption[];
  explainability_id?: string;
  command?: string;
}

export interface IndicatorItem {
  name: string;
  value: string;
  trend: string;
  severity: string;
  explanation: string;
}

export interface EngineeringBriefDTO {
  headline: string;
  body: string[];
  narrative?: string;
  next_action?: string;
  priority_reason?: string;
  fix_command?: string;
  kicker?: string;
  repo_id?: string;
  finding_count?: number;
  health_status?: string;
  last_scan_at?: string | null;
  source?: string;
}

export interface DecisionQueueDTO {
  items: DecisionItem[];
  decisions?: ComparativeDecision[];
  count: number;
  scan_id?: string;
}

export interface RiskDeltaDTO {
  classification: string;
  risk_score: number;
  introduced: number;
  fixed: number;
  regressed: number;
  since: string;
}

export interface IndicatorStripDTO {
  indicators: IndicatorItem[];
}

export interface RecommendationListDTO {
  items: DecisionItem[];
  count: number;
}

export interface TrendSeriesDTO {
  label: string;
  points: Array<{ at: string; value: number | string }>;
  trend?: string;
  score?: number;
}

export interface TechnicalDebtDTO {
  finding_count: number;
  by_severity: Record<string, number>;
}

export interface ArchitectureHealthDTO {
  grade: string;
  score: number;
  review_status: string;
}

export interface BenchmarkDTO {
  score: number;
  grade: string;
}

export interface HotspotDTO {
  items: Array<{ path: string; finding_count: number }>;
  finding_count: number;
}

export interface SecurityBriefDTO {
  headline: string;
  body: string[];
}

export interface ReachabilityDTO {
  reachable_findings: number;
  total_findings: number;
  coverage_pct: number;
  grade?: string;
}

export interface ExecutiveSummaryDTO {
  headline: string;
  body: string[];
}

export interface ExecutiveKPIStripDTO {
  grade: string;
  score: number;
  health_status: string;
  blocked_items: number;
  approval_required: number;
}

export interface ExecutiveRiskPostureDTO {
  classification: string;
  reachable_issues: number;
  total_issues: number;
  trend: string;
}

export interface ExecutiveDecisionsDTO {
  items: DecisionItem[];
  count: number;
}

export interface RiskDistributionDTO {
  critical: number;
  high: number;
  medium: number;
  total: number;
}

export interface DependencyRiskDTO {
  count: number;
  severity: string;
}

export interface SecretDetectionDTO {
  count: number;
  blocked: number;
}

export interface ExploitabilityDTO {
  high_risk_count: number;
  coverage_pct: number;
}

export interface AttackSurfaceDTO {
  security_findings: number;
  total_findings: number;
  risk_classification: string;
}

export interface ComplianceDTO {
  policy_results: number;
  blocked_policies: number;
  approval_required: number;
}

export type BatchAWidgetProps<T> = WorkspaceWidgetProps<T>;
