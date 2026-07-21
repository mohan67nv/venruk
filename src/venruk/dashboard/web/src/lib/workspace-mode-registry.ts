import { FACE_MODES, type FaceModeRegistration } from "@/lib/workspace-modes";
import { tierEntitlementsFor } from "@/lib/entitlements";
import { getVenrukTier } from "@/lib/v1-api";

/**
 * Sidebar mode registry — single hook point for which Face modes appear in navigation.
 */
export const WorkspaceModeRegistry = {
  /** Full static catalog — all registered Face modes. */
  allModes: FACE_MODES,

  /**
   * Modes rendered in the sidebar. Tier-based limit from entitlements manifest.
   */
  getSidebarModes(): readonly FaceModeRegistration[] {
    const tier = getVenrukTier().toLowerCase();
    const limit = tierEntitlementsFor(tier).face_modes_max;
    return FACE_MODES.slice(0, limit);
  },
} as const;
