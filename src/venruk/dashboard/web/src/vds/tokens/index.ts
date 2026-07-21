/**
 * VDS design tokens — single source for TS consumers.
 * CSS custom properties defined in materials.css + theme overrides.
 */

export const spacing = {
  /** 8-point grid */
  0: "0",
  1: "var(--space-1)", // 8px
  2: "var(--space-2)", // 16px
  3: "var(--space-3)", // 24px
  4: "var(--space-4)", // 32px
  5: "var(--space-5)", // 40px
  6: "var(--space-6)", // 48px
} as const;

export const radius = {
  sm: "var(--radius-sm)",
  md: "var(--radius-md)",
  lg: "var(--radius-lg)",
  full: "999px",
} as const;

export const elevation = {
  ambient: "var(--shadow-ambient)",
  elevated: "var(--shadow-elevated)",
  glow: "var(--shadow-glow)",
} as const;

export const typography = {
  fontSans: "var(--font-sans)",
  sizeXs: "0.75rem",
  sizeSm: "0.875rem",
  sizeMd: "1rem",
  sizeLg: "1.125rem",
  sizeXl: "1.25rem",
  weightNormal: "400",
  weightMedium: "500",
  weightSemibold: "600",
  weightBold: "700",
} as const;

export const motion = {
  fast: "var(--motion-fast)",
  normal: "var(--motion-normal)",
  loading: "vds-motion-loading",
  thinking: "vds-motion-thinking",
  execution: "vds-motion-execution",
  complete: "vds-motion-complete",
} as const;

export const vdsTokens = {
  color: {
    bgDefault: "var(--bg-default)",
    bgSurface: "var(--bg-surface)",
    bgSurfaceHover: "var(--bg-surface-hover)",
    bgSurfaceActive: "var(--bg-surface-active)",
    textDefault: "var(--text-default)",
    textMuted: "var(--text-muted)",
    primary: "var(--primary-default)",
    primaryHover: "var(--primary-hover)",
    secondary: "var(--secondary-default)",
    accent: "var(--accent-default)",
    border: "var(--border-default)",
    borderStrong: "var(--border-strong)",
    danger: "var(--danger-default)",
    warning: "var(--warning-default)",
    info: "var(--info-default)",
  },
  spacing,
  radius,
  elevation,
  typography,
  motion,
} as const;

export type VdsTokens = typeof vdsTokens;
