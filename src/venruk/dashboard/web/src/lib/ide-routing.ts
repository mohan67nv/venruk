export type PreferredIde = "vscode" | "cursor" | "jetbrains" | "github";

const STORAGE_KEY = "venruk.preferred_ide";

const IDE_LABELS: Record<PreferredIde, string> = {
  vscode: "VS Code",
  cursor: "Cursor",
  jetbrains: "JetBrains",
  github: "GitHub",
};

export function getPreferredIde(): PreferredIde | null {
  if (typeof window === "undefined") {
    return null;
  }
  const value = window.localStorage.getItem(STORAGE_KEY);
  if (value === "vscode" || value === "cursor" || value === "jetbrains" || value === "github") {
    return value;
  }
  return null;
}

export function setPreferredIde(ide: PreferredIde): void {
  window.localStorage.setItem(STORAGE_KEY, ide);
}

export function preferredIdeLabel(ide: PreferredIde | null): string {
  return ide ? IDE_LABELS[ide] : "Open Code";
}

export function buildIdeUrl(
  ide: PreferredIde,
  params: {
    filePath: string;
    lineNumber?: number;
    projectName?: string;
    githubRepoUrl?: string;
  },
): string {
  const line = params.lineNumber ?? 1;
  const path = params.filePath;
  switch (ide) {
    case "vscode":
      return `vscode://file/${path}:${line}`;
    case "cursor":
      return `cursor://file/${path}:${line}`;
    case "jetbrains": {
      const project = encodeURIComponent(params.projectName ?? "venruk");
      return `jetbrains://idea/navigate/reference?project=${project}&path=${encodeURIComponent(`${path}:${line}`)}`;
    }
    case "github": {
      const base = params.githubRepoUrl?.replace(/\/$/, "") ?? "";
      const branch = "main";
      return `${base}/blob/${branch}/${path.replace(/^\//, "")}#L${line}`;
    }
    default:
      return "#";
  }
}

export const IDE_OPTIONS: PreferredIde[] = ["vscode", "cursor", "jetbrains", "github"];
