/** VDS token aliases — extend globals.css dark palette (S1 skeleton). */
export const vdsTokens = {
  color: {
    bgDefault: "var(--bg-default)",
    bgSurface: "var(--bg-surface)",
    textDefault: "var(--text-default)",
    textMuted: "var(--text-muted)",
    primary: "var(--primary-default)",
    danger: "var(--danger-default)",
    warning: "var(--warning-default)",
    info: "var(--info-default)",
  },
  motion: {
    fast: "var(--transition-fast)",
    normal: "var(--transition-normal)",
  },
} as const;
