import type { Density, FaceModeId, ReportProfile } from "@/lib/workspace-modes";

const PREFS_KEY = "venruk.face.prefs.v1";

export interface ModePreferences {
  profile: ReportProfile;
  density: Density;
}

type PrefsStore = Partial<Record<FaceModeId, ModePreferences>>;

function readStore(): PrefsStore {
  if (typeof window === "undefined") {
    return {};
  }
  try {
    const raw = window.localStorage.getItem(PREFS_KEY);
    if (!raw) {
      return {};
    }
    return JSON.parse(raw) as PrefsStore;
  } catch {
    return {};
  }
}

function writeStore(store: PrefsStore): void {
  if (typeof window === "undefined") {
    return;
  }
  window.localStorage.setItem(PREFS_KEY, JSON.stringify(store));
}

export function loadModePreferences(
  modeId: FaceModeId,
  defaults: ModePreferences,
): ModePreferences {
  const stored = readStore()[modeId];
  return stored ?? defaults;
}

export function saveModePreferences(modeId: FaceModeId, prefs: ModePreferences): void {
  const store = readStore();
  store[modeId] = prefs;
  writeStore(store);
}

export function parseWorkspaceSearchParams(search: string): {
  mode: FaceModeId | null;
  profile: ReportProfile | null;
  density: Density | null;
} {
  const params = new URLSearchParams(search);
  const mode = params.get("mode");
  const profile = params.get("profile");
  const density = params.get("density");

  return {
    mode: mode as FaceModeId | null,
    profile: profile as ReportProfile | null,
    density: density as Density | null,
  };
}

export function buildWorkspaceSearchParams(
  modeId: FaceModeId,
  profile: ReportProfile,
  density: Density,
): string {
  const params = new URLSearchParams({
    mode: modeId,
    profile,
    density,
  });
  return `?${params.toString()}`;
}
