import type { FaceModeId } from "@/lib/workspace-modes";

export interface CommandAction {
  id: string;
  label: string;
  hint?: string;
  keywords?: string;
  group?: CommandPaletteGroup;
  run: () => void;
}

export type CommandPaletteGroup = "navigation" | "modes" | "workspace" | "export" | "help";

export const COMMAND_PALETTE_GROUP_LABELS: Record<CommandPaletteGroup, string> = {
  navigation: "Navigate",
  modes: "Face modes",
  workspace: "Workspace",
  export: "Export & share",
  help: "Help",
};

export const COMMAND_PALETTE_GROUP_ORDER: readonly CommandPaletteGroup[] = [
  "navigation",
  "modes",
  "workspace",
  "export",
  "help",
];

export interface GotoModeAction {
  modeId: FaceModeId;
  label: string;
  keys: string;
}

export const GOTO_MODE_ACTIONS: GotoModeAction[] = [
  { modeId: "engineering", label: "Engineering mode", keys: "g e" },
  { modeId: "executive", label: "Executive mode", keys: "g x" },
  { modeId: "security", label: "Security mode", keys: "g s" },
  { modeId: "platform", label: "Platform mode", keys: "g p" },
  { modeId: "fleet", label: "Fleet mode", keys: "g f" },
  { modeId: "repository", label: "Repository mode", keys: "g r" },
  { modeId: "compliance", label: "Compliance mode", keys: "g c" },
  { modeId: "workflow", label: "Workflow mode", keys: "g w" },
  { modeId: "trends", label: "Trends mode", keys: "g t" },
  { modeId: "benchmarks", label: "Benchmarks mode", keys: "g b" },
];

export const SHORTCUT_HELP_ROWS: { keys: string; action: string }[] = [
  { keys: "⌘K / Ctrl+K", action: "Open command palette" },
  { keys: "g then e", action: "Engineering mode" },
  { keys: "g then x", action: "Executive mode" },
  { keys: "g then s", action: "Security mode" },
  { keys: "g then p", action: "Platform mode" },
  { keys: "g then f", action: "Fleet mode" },
  { keys: "g then r", action: "Repository mode" },
  { keys: "g then c", action: "Compliance mode" },
  { keys: "g then w", action: "Workflow mode" },
  { keys: "g then t", action: "Trends mode" },
  { keys: "g then b", action: "Benchmarks mode" },
  { keys: "d", action: "Cycle density (summary → standard → forensic)" },
  { keys: "p", action: "Cycle profile (developer → lead → executive → compliance)" },
  { keys: "s", action: "Scan now (confirmation required)" },
  { keys: "n", action: "Open notifications" },
  { keys: "?", action: "Show this shortcut help" },
  { keys: "Escape", action: "Close palette, help, or dialog" },
];

export function isTypingTarget(target: EventTarget | null): boolean {
  if (!(target instanceof HTMLElement)) {
    return false;
  }
  const tag = target.tagName.toLowerCase();
  return tag === "input" || tag === "textarea" || tag === "select" || target.isContentEditable;
}

export function isMetaK(event: KeyboardEvent): boolean {
  return (event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k";
}
