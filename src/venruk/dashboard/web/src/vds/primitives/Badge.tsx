import React from "react";

export type BadgeTone = "neutral" | "primary" | "danger";

export interface BadgeProps {
  children: React.ReactNode;
  tone?: BadgeTone;
  className?: string;
}

export default function Badge({ children, tone = "neutral", className }: BadgeProps) {
  const toneClass = tone === "neutral" ? "" : ` vds-badge--${tone}`;
  return <span className={`vds-badge${toneClass}${className ? ` ${className}` : ""}`}>{children}</span>;
}
