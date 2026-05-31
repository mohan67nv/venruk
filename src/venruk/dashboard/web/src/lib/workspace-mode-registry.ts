import { FACE_MODES, type FaceModeRegistration } from "@/lib/workspace-modes";

/**
 * Sidebar mode registry — single hook point for which Face modes appear in navigation.
 *
 * S10 / development: all 10 modes are visible so every view can be exercised while building.
 * Production filtering (role + tier + capabilities) is a Foundation Sprint deliverable.
 */
export const WorkspaceModeRegistry = {
  /** Full static catalog — all registered Face modes. */
  allModes: FACE_MODES,

  /**
   * Modes rendered in the sidebar. S10 returns the full catalog unchanged.
   */
  getSidebarModes(): readonly FaceModeRegistration[] {
    // TODO Foundation: filter available_modes from
    // UserContext.available_modes after auth scopes
    // are implemented. Currently shows all modes.
    return FACE_MODES;
  },
} as const;
