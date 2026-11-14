"use client";

import {
  createContext,
  useCallback,
  useContext,
  useLayoutEffect,
  useMemo,
  useState,
} from "react";

import {
  DEFAULT_VENRUK_THEME,
  isVenrukThemeId,
  listVenrukThemes,
  loadStoredTheme,
  saveStoredTheme,
  type VenrukThemeId,
} from "@/vds/themes";
import { applyVenrukTheme } from "@/vds/themes";

export { THEME_STORAGE_KEY } from "@/vds/themes";

type ThemeContextValue = {
  themeId: VenrukThemeId;
  setThemeId: (themeId: VenrukThemeId) => void;
  themes: ReturnType<typeof listVenrukThemes>;
};

const ThemeContext = createContext<ThemeContextValue | null>(null);

function readInitialTheme(): VenrukThemeId {
  if (typeof window === "undefined") {
    return DEFAULT_VENRUK_THEME;
  }
  return loadStoredTheme() ?? DEFAULT_VENRUK_THEME;
}

export function ThemeProvider({ children }: { children: React.ReactNode }) {
  const [themeId, setThemeIdState] = useState<VenrukThemeId>(readInitialTheme);

  useLayoutEffect(() => {
    applyVenrukTheme(themeId);
  }, [themeId]);

  const setThemeId = useCallback((next: VenrukThemeId) => {
    if (!isVenrukThemeId(next)) {
      return;
    }
    setThemeIdState(next);
    saveStoredTheme(next);
    applyVenrukTheme(next);
  }, []);

  const value = useMemo(
    () => ({
      themeId,
      setThemeId,
      themes: listVenrukThemes(),
    }),
    [themeId, setThemeId],
  );

  return <ThemeContext.Provider value={value}>{children}</ThemeContext.Provider>;
}

export function useVenrukTheme(): ThemeContextValue {
  const ctx = useContext(ThemeContext);
  if (!ctx) {
    throw new Error("useVenrukTheme must be used within ThemeProvider");
  }
  return ctx;
}

export function useVenrukThemeOptional(): ThemeContextValue | null {
  return useContext(ThemeContext);
}
