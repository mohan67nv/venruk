/** Central Venruk Face theme registry — layout/spacing stay identical across themes. */

export type VenrukThemeId =
  | "obsidian-glass"
  | "dark"
  | "executive-paper"
  | "executive-hybrid"
  | "editor-gray"
  | "high-contrast"
  | "venruk";

export type VenrukThemeTokens = {
  id: VenrukThemeId;
  label: string;
  description: string;
  dataAttribute: string;
  colorScheme: "dark" | "light" | "light dark";
  family: "glass" | "paper" | "brand";
  tokens: {
    primary: string;
    secondary: string;
    accent: string;
    background: string;
    card: string;
    text: string;
    textSecondary: string;
    border: string;
  };
};

export const THEME_STORAGE_KEY = "venruk.face.theme";

export const VENRUK_THEMES: Record<VenrukThemeId, VenrukThemeTokens> = {
  "obsidian-glass": {
    id: "obsidian-glass",
    label: "Obsidian Glass",
    description: "Premium Apple-grade dark glass — ambient depth, hairline borders.",
    dataAttribute: "obsidian-glass",
    colorScheme: "dark",
    family: "glass",
    tokens: {
      primary: "#5AC8FA",
      secondary: "#64D2FF",
      accent: "#30D158",
      background: "#0B0F14",
      card: "rgba(255,255,255,0.06)",
      text: "#F5F5F7",
      textSecondary: "#98989D",
      border: "rgba(255,255,255,0.10)",
    },
  },
  dark: {
    id: "dark",
    label: "Classic Dark",
    description: "Original Supabase-style dark console.",
    dataAttribute: "dark",
    colorScheme: "dark",
    family: "glass",
    tokens: {
      primary: "#24b47e",
      secondary: "#0070f3",
      accent: "#24b47e",
      background: "#1c1c1c",
      card: "#2a2a2a",
      text: "#ededed",
      textSecondary: "#a1a1aa",
      border: "#3e3e3e",
    },
  },
  "executive-paper": {
    id: "executive-paper",
    label: "Executive Paper",
    description: "Light paper surfaces — boardroom and export views.",
    dataAttribute: "executive-paper",
    colorScheme: "light",
    family: "paper",
    tokens: {
      primary: "#0F766E",
      secondary: "#0891B2",
      accent: "#059669",
      background: "#F1F5F9",
      card: "#FFFFFF",
      text: "#0F172A",
      textSecondary: "#64748B",
      border: "#E2E8F0",
    },
  },
  "executive-hybrid": {
    id: "executive-hybrid",
    label: "Executive Hybrid",
    description: "Executive Paper content with dark sidebar continuity (M007).",
    dataAttribute: "executive-hybrid",
    colorScheme: "light",
    family: "paper",
    tokens: {
      primary: "#0F766E",
      secondary: "#0891B2",
      accent: "#059669",
      background: "#F1F5F9",
      card: "#FFFFFF",
      text: "#0F172A",
      textSecondary: "#64748B",
      border: "#E2E8F0",
    },
  },
  "editor-gray": {
    id: "editor-gray",
    label: "Editor Gray",
    description: "VS Code / Cursor flat gray — admin and long IDE sessions.",
    dataAttribute: "editor-gray",
    colorScheme: "dark",
    family: "glass",
    tokens: {
      primary: "#3794FF",
      secondary: "#3794FF",
      accent: "#4EC9B0",
      background: "#1E1E1E",
      card: "#2D2D2D",
      text: "#CCCCCC",
      textSecondary: "#858585",
      border: "#3C3C3C",
    },
  },
  "high-contrast": {
    id: "high-contrast",
    label: "High Contrast",
    description: "Maximum contrast for accessibility and low-vision use.",
    dataAttribute: "high-contrast",
    colorScheme: "dark",
    family: "paper",
    tokens: {
      primary: "#00E5FF",
      secondary: "#FFE600",
      accent: "#00FF88",
      background: "#000000",
      card: "#0A0A0A",
      text: "#FFFFFF",
      textSecondary: "#D4D4D4",
      border: "#FFFFFF",
    },
  },
  venruk: {
    id: "venruk",
    label: "Venruk",
    description: "Brand theme — ink navigation, warm-gray canvas, white cards.",
    dataAttribute: "venruk",
    colorScheme: "light dark",
    family: "brand",
    tokens: {
      primary: "#83A2DB",
      secondary: "#10141A",
      accent: "#83A2DB",
      background: "#E4E4E4",
      card: "#FFFFFF",
      text: "#10141A",
      textSecondary: "#6B7280",
      border: "rgba(16,20,26,0.06)",
    },
  },
};

/** Premium glass default — Obsidian Glass. */
export const DEFAULT_VENRUK_THEME: VenrukThemeId = "obsidian-glass";

const THEME_IDS = Object.keys(VENRUK_THEMES) as VenrukThemeId[];

export function isVenrukThemeId(value: string): value is VenrukThemeId {
  return (THEME_IDS as string[]).includes(value);
}

export function getVenrukTheme(themeId: VenrukThemeId): VenrukThemeTokens {
  return VENRUK_THEMES[themeId];
}

export function listVenrukThemes(): VenrukThemeTokens[] {
  return THEME_IDS.map((id) => VENRUK_THEMES[id]);
}

export function themeDataAttribute(themeId: VenrukThemeId): string {
  return VENRUK_THEMES[themeId].dataAttribute;
}

const THEME_COLOR_META = "theme-color";

function ensureThemeColorMeta(): HTMLMetaElement {
  const existing = document.querySelector<HTMLMetaElement>(`meta[name="${THEME_COLOR_META}"]`);
  if (existing) {
    return existing;
  }
  const meta = document.createElement("meta");
  meta.name = THEME_COLOR_META;
  document.head.appendChild(meta);
  return meta;
}

/** Central theme apply — bootstrap script, ThemeProvider, and Sidebar all use this. */
export function applyVenrukTheme(themeId: VenrukThemeId): void {
  if (typeof document === "undefined" || !isVenrukThemeId(themeId)) {
    return;
  }
  const theme = VENRUK_THEMES[themeId];
  const root = document.documentElement;
  root.dataset.theme = theme.dataAttribute;
  root.style.colorScheme = theme.colorScheme;
  ensureThemeColorMeta().content = theme.tokens.background;
}

/** @deprecated Use applyVenrukTheme */
export function applyThemeToDocument(themeId: VenrukThemeId): void {
  applyVenrukTheme(themeId);
}

export function readVenrukThemeFromDom(): VenrukThemeId | null {
  if (typeof document === "undefined") {
    return null;
  }
  const attr = document.documentElement.dataset.theme;
  if (!attr) {
    return null;
  }
  const match = Object.values(VENRUK_THEMES).find((t) => t.dataAttribute === attr);
  return match?.id ?? null;
}

export function loadStoredTheme(): VenrukThemeId | null {
  if (typeof window === "undefined") {
    return null;
  }
  try {
    const raw = window.localStorage.getItem(THEME_STORAGE_KEY);
    if (!raw) {
      return null;
    }
    // Migrate legacy stored values
    if (
      raw === "obsidian-glass" ||
      raw === "dark" ||
      raw === "executive-paper" ||
      raw === "executive-hybrid" ||
      raw === "editor-gray" ||
      raw === "high-contrast" ||
      raw === "venruk"
    ) {
      return raw;
    }
    return null;
  } catch {
    return null;
  }
}

export function saveStoredTheme(themeId: VenrukThemeId): void {
  if (typeof window === "undefined") {
    return;
  }
  window.localStorage.setItem(THEME_STORAGE_KEY, themeId);
}
