import type { ViewKind } from "@/lib/types";

export type FaceModeId =
  | "engineering"
  | "executive"
  | "security"
  | "platform"
  | "fleet"
  | "repository"
  | "compliance"
  | "workflow"
  | "trends"
  | "benchmarks";

export type ReportProfile = "developer" | "lead" | "executive" | "compliance";
export type Density = "summary" | "standard" | "forensic";

export interface FaceModeRegistration {
  modeId: FaceModeId;
  label: string;
  viewKind: ViewKind;
  defaultProfile: ReportProfile;
  defaultDensity: Density;
  order: number;
}

/** Ten static Face mode definitions — policy/PR are persona-only (no sidebar slot).
 *  Sidebar visibility is controlled by WorkspaceModeRegistry (S10: all modes). */
export const FACE_MODES: readonly FaceModeRegistration[] = [
  { modeId: "engineering", label: "Engineering", viewKind: "engineering", defaultProfile: "developer", defaultDensity: "standard", order: 0 },
  { modeId: "executive", label: "Executive", viewKind: "executive", defaultProfile: "executive", defaultDensity: "summary", order: 1 },
  { modeId: "security", label: "Security", viewKind: "security", defaultProfile: "developer", defaultDensity: "standard", order: 2 },
  { modeId: "platform", label: "Platform", viewKind: "platform", defaultProfile: "lead", defaultDensity: "standard", order: 3 },
  { modeId: "fleet", label: "Fleet", viewKind: "fleet", defaultProfile: "lead", defaultDensity: "standard", order: 4 },
  { modeId: "repository", label: "Repository", viewKind: "repository", defaultProfile: "developer", defaultDensity: "standard", order: 5 },
  { modeId: "compliance", label: "Compliance", viewKind: "compliance", defaultProfile: "compliance", defaultDensity: "standard", order: 6 },
  { modeId: "workflow", label: "Workflow", viewKind: "workflow", defaultProfile: "lead", defaultDensity: "standard", order: 7 },
  { modeId: "trends", label: "Trends", viewKind: "trends", defaultProfile: "lead", defaultDensity: "standard", order: 8 },
  { modeId: "benchmarks", label: "Benchmarks", viewKind: "benchmarks", defaultProfile: "developer", defaultDensity: "standard", order: 9 },
] as const;

export const DEFAULT_FACE_MODE: FaceModeRegistration = FACE_MODES[0];

export function isFaceModeId(value: string): value is FaceModeId {
  return FACE_MODES.some((mode) => mode.modeId === value);
}

export function getFaceMode(modeId: string): FaceModeRegistration | undefined {
  return FACE_MODES.find((mode) => mode.modeId === modeId);
}

export function getFaceModeByViewKind(viewKind: string): FaceModeRegistration | undefined {
  return FACE_MODES.find((mode) => mode.viewKind === viewKind);
}
