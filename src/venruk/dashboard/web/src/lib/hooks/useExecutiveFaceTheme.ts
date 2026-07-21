"use client";

import { useEffect, useRef } from "react";

import type { ReportProfile } from "@/lib/types";
import type { FaceModeId } from "@/lib/workspace-modes";
import { useVenrukThemeOptional } from "@/vds/themes/ThemeProvider";
import type { VenrukThemeId } from "@/vds/themes";

/**
 * M006 — Executive Paper: auto-apply light theme while Executive mode + executive profile are active.
 * Restores the user's prior theme when leaving that combination.
 */
export function useExecutiveFaceTheme(activeModeId: FaceModeId, profile: ReportProfile): void {
  const theme = useVenrukThemeOptional();
  const savedThemeRef = useRef<VenrukThemeId | null>(null);

  useEffect(() => {
    if (!theme) {
      return;
    }

    const shouldApply = activeModeId === "executive" && profile === "executive";

    if (shouldApply) {
      if (savedThemeRef.current === null) {
        savedThemeRef.current = theme.themeId;
      }
      if (theme.themeId !== "executive-paper") {
        theme.setThemeId("executive-paper");
      }
      return () => {
        const restore = savedThemeRef.current;
        savedThemeRef.current = null;
        if (restore && restore !== "executive-paper") {
          theme.setThemeId(restore);
        }
      };
    }

    const restore = savedThemeRef.current;
    if (restore && theme.themeId === "executive-paper") {
      savedThemeRef.current = null;
      theme.setThemeId(restore);
    }
  }, [activeModeId, profile, theme]);
}
