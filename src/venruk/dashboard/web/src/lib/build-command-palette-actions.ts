import {
  GOTO_MODE_ACTIONS,
  type CommandAction,
} from "@/lib/keyboard-shortcuts";
import { buildPassportUrl } from "@/lib/knowledge-detail-url";
import type { Density, ReportProfile } from "@/lib/types";
import { downloadWorkspaceExport } from "@/lib/workspace-exports";
import type { FaceModeId } from "@/lib/workspace-modes";
import {
  buildWorkspaceUrl,
  type PlatformWorkspace,
  type PlatformWorkspaceId,
} from "@/lib/workspace-platform-routes";

const PROFILES: ReportProfile[] = ["developer", "lead", "executive", "compliance"];
const DENSITIES: Density[] = ["summary", "standard", "forensic"];

function cycleValue<T extends string>(values: readonly T[], current: T): T {
  const index = values.indexOf(current);
  return values[(index + 1) % values.length];
}

export interface BuildCommandPaletteActionsOptions {
  platformId: PlatformWorkspaceId;
  activeModeId: FaceModeId;
  profile: ReportProfile;
  density: Density;
  visiblePlatformWorkspaces: readonly PlatformWorkspace[];
  venrukAiLabel: string;
  onPlatformChange: (platform: PlatformWorkspaceId) => void;
  onModeChange: (modeId: FaceModeId) => void;
  onProfileChange: (profile: ReportProfile) => void;
  onDensityChange: (density: Density) => void;
  onOpenHelp: () => void;
  onOpenScanConfirm: () => void;
  onOpenNotifications: () => void;
  onOpenPrReview: () => void;
  onNavigate: (path: string) => void;
  onToast: (toast: { title: string; description?: string; tone?: "success" | "danger" | "neutral" }) => void;
}

/** M024 — grouped command palette actions for WorkspaceShell. */
export function buildCommandPaletteActions(options: BuildCommandPaletteActionsOptions): CommandAction[] {
  const {
    platformId,
    activeModeId,
    profile,
    density,
    visiblePlatformWorkspaces,
    venrukAiLabel,
    onPlatformChange,
    onModeChange,
    onProfileChange,
    onDensityChange,
    onOpenHelp,
    onOpenScanConfirm,
    onOpenNotifications,
    onOpenPrReview,
    onNavigate,
    onToast,
  } = options;

  const platformActions: CommandAction[] = visiblePlatformWorkspaces
    .filter((workspace) => workspace.id !== platformId)
    .map((workspace) => ({
      id: `platform-${workspace.id}`,
      label: `Go to ${workspace.label}`,
      hint: workspace.path,
      keywords: `${workspace.id} ${workspace.label}`,
      group: "navigation" as const,
      run: () => onPlatformChange(workspace.id),
    }));

  const modeActions: CommandAction[] = GOTO_MODE_ACTIONS.map((item) => ({
    id: `mode-${item.modeId}`,
    label: item.label,
    hint: item.keys,
    keywords: item.modeId,
    group: "modes" as const,
    run: () => onModeChange(item.modeId),
  }));

  return [
    ...platformActions,
    {
      id: "go-home",
      label: "Go to Home",
      hint: "/",
      group: "navigation",
      run: () => onPlatformChange("home"),
    },
    {
      id: "go-onboarding",
      label: "Open onboarding wizard",
      hint: "/onboarding",
      keywords: "onboarding setup day one connect scan",
      group: "navigation",
      run: () => onNavigate("/onboarding"),
    },
    {
      id: "go-notifications-page",
      label: "Open notifications center",
      hint: "/notifications",
      keywords: "notifications alerts feed inbox",
      group: "navigation",
      run: () => onNavigate("/notifications"),
    },
    {
      id: "go-knowledge",
      label: "Open Knowledge library",
      hint: "/knowledge",
      keywords: "knowledge blueprints passport publish",
      group: "navigation",
      run: () => onNavigate("/knowledge"),
    },
    {
      id: "go-passport",
      label: "View engineering passport",
      hint: buildPassportUrl(),
      keywords: "passport identity health stack",
      group: "navigation",
      run: () => onNavigate(buildPassportUrl()),
    },
    {
      id: "go-execution",
      label: "Open Execution workspace",
      hint: "/execution",
      keywords: "execution remediation queue fix",
      group: "navigation",
      run: () => onNavigate("/execution"),
    },
    {
      id: "venruk-ai",
      label: `Open ${venrukAiLabel}`,
      hint: "/venruk-ai",
      keywords: "venruk ai assistant ask chat intelligence copilot",
      group: "navigation",
      run: () => onNavigate("/venruk-ai"),
    },
    ...modeActions,
    {
      id: "export-url",
      label: "Copy workspace link",
      hint: "export",
      keywords: "export share deep link",
      group: "workspace",
      run: () => {
        const url = new URL(
          buildWorkspaceUrl({
            platform: platformId,
            modeId: activeModeId,
            profile,
            density,
          }),
          window.location.origin,
        );
        void navigator.clipboard?.writeText(url.toString());
        onToast({ title: "Link copied", description: "Workspace deep link copied to clipboard." });
      },
    },
    {
      id: "cycle-density",
      label: "Cycle density",
      hint: "d",
      group: "workspace",
      run: () => onDensityChange(cycleValue(DENSITIES, density)),
    },
    {
      id: "cycle-profile",
      label: "Cycle profile",
      hint: "p",
      group: "workspace",
      run: () => onProfileChange(cycleValue(PROFILES, profile)),
    },
    {
      id: "scan",
      label: "Run scan",
      hint: "s",
      group: "workspace",
      run: () => onOpenScanConfirm(),
    },
    {
      id: "notifications",
      label: "Open notifications drawer",
      hint: "n",
      keywords: "notifications feed alerts",
      group: "workspace",
      run: () => onOpenNotifications(),
    },
    {
      id: "pr-review",
      label: "Open PR review",
      hint: "pr",
      keywords: "pull request review findings",
      group: "workspace",
      run: () => onOpenPrReview(),
    },
    {
      id: "export-pdf",
      label: "Export PDF report",
      hint: "export pdf",
      keywords: "export download report",
      group: "export",
      run: () => {
        void downloadWorkspaceExport("pdf", profile)
          .then(() => {
            onToast({ title: "Export started", description: "PDF report downloaded." });
          })
          .catch(() => {
            onToast({ title: "Export failed", description: "Could not export PDF.", tone: "danger" });
          });
      },
    },
    {
      id: "export-html",
      label: "Export HTML report",
      hint: "export html",
      keywords: "export download html",
      group: "export",
      run: () => {
        void downloadWorkspaceExport("html", profile)
          .then(() => {
            onToast({ title: "Export started", description: "HTML report downloaded." });
          })
          .catch(() => {
            onToast({ title: "Export failed", description: "Could not export HTML.", tone: "danger" });
          });
      },
    },
    {
      id: "export-sarif",
      label: "Export SARIF",
      hint: "export sarif",
      keywords: "export sarif findings",
      group: "export",
      run: () => {
        void downloadWorkspaceExport("sarif", profile)
          .then(() => {
            onToast({ title: "Export started", description: "SARIF file downloaded." });
          })
          .catch(() => {
            onToast({ title: "Export failed", description: "Could not export SARIF.", tone: "danger" });
          });
      },
    },
    {
      id: "shortcuts",
      label: "Keyboard shortcuts",
      hint: "?",
      group: "help",
      run: () => onOpenHelp(),
    },
  ];
}
