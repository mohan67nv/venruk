import React from "react";

import type { FaceModeId } from "@/lib/workspace-modes";
import type { PlatformWorkspaceId } from "@/lib/workspace-platform-routes";

const SVG_PROPS = {
  width: 18,
  height: 18,
  viewBox: "0 0 24 24",
  fill: "none",
  stroke: "currentColor",
  strokeWidth: 1.75,
  strokeLinecap: "round" as const,
  strokeLinejoin: "round" as const,
};

export function PlatformIcon({ platformId }: { platformId: PlatformWorkspaceId }) {
  switch (platformId) {
    case "home":
      return (
        <svg {...SVG_PROPS}>
          <path d="M3 10.5 12 3l9 7.5" />
          <path d="M5 9.5V20h14V9.5" />
        </svg>
      );
    case "engineering":
      return (
        <svg {...SVG_PROPS}>
          <path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z" />
        </svg>
      );
    case "execution":
      return (
        <svg {...SVG_PROPS}>
          <circle cx="6" cy="6" r="3" />
          <circle cx="18" cy="12" r="3" />
          <circle cx="6" cy="18" r="3" />
          <path d="M8.5 7.5 15.5 10.5M8.5 16.5 15.5 13.5" />
        </svg>
      );
    case "knowledge":
      return (
        <svg {...SVG_PROPS}>
          <path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20" />
          <path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z" />
        </svg>
      );
    case "organization":
      return (
        <svg {...SVG_PROPS}>
          <rect x="3" y="3" width="7" height="7" rx="1" />
          <rect x="14" y="3" width="7" height="7" rx="1" />
          <rect x="3" y="14" width="7" height="7" rx="1" />
          <rect x="14" y="14" width="7" height="7" rx="1" />
        </svg>
      );
    default:
      return (
        <svg {...SVG_PROPS}>
          <circle cx="12" cy="12" r="3" />
          <path d="M12 1v2M12 21v2M4.22 4.22l1.42 1.42M18.36 18.36l1.42 1.42M1 12h2M21 12h2M4.22 19.78l1.42-1.42M18.36 5.64l1.42-1.42" />
        </svg>
      );
  }
}

export function ModeIcon({ modeId }: { modeId: FaceModeId }) {
  switch (modeId) {
    case "security":
      return (
        <svg {...SVG_PROPS}>
          <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />
        </svg>
      );
    case "executive":
      return (
        <svg {...SVG_PROPS}>
          <path d="M3 3v18h18" />
          <path d="M7 16l4-8 4 4 6-10" />
        </svg>
      );
    default:
      return <PlatformIcon platformId="engineering" />;
  }
}
