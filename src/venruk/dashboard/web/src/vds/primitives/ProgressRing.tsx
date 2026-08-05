"use client";

import React from "react";

interface ProgressRingProps {
  value: number;
  max?: number;
  size?: number;
  stroke?: number;
  label?: React.ReactNode;
  sublabel?: React.ReactNode;
  tone?: "primary" | "success" | "warning" | "danger" | "neutral";
  className?: string;
  animate?: boolean;
}

const TONE_VAR: Record<NonNullable<ProgressRingProps["tone"]>, string> = {
  primary: "var(--primary-default, #5ac8fa)",
  success: "var(--success, #30d158)",
  warning: "var(--warning, #ffd60a)",
  danger: "var(--danger, #ff453a)",
  neutral: "var(--text-muted, #98989d)",
};

/** Animated conic progress ring — theme-token colors, respects reduced motion. */
export default function ProgressRing({
  value,
  max = 100,
  size = 120,
  stroke = 10,
  label,
  sublabel,
  tone = "primary",
  className = "",
  animate = true,
}: ProgressRingProps) {
  const pct = Math.max(0, Math.min(100, (Number(value) / max) * 100));
  const color = TONE_VAR[tone];

  return (
    <div
      className={`vds-progress-ring${animate ? " vds-progress-ring--animate" : ""} ${className}`.trim()}
      style={
        {
          width: size,
          height: size,
          ["--ring-pct" as string]: pct,
          ["--ring-color" as string]: color,
          ["--ring-stroke" as string]: `${stroke}px`,
        } as React.CSSProperties
      }
      role="img"
      aria-label={typeof label === "string" ? String(label) : `Progress ${Math.round(pct)}%`}
    >
      <div className="vds-progress-ring__disc">
        <div className="vds-progress-ring__label">{label ?? Math.round(pct)}</div>
        {sublabel ? <div className="vds-progress-ring__sub">{sublabel}</div> : null}
      </div>
    </div>
  );
}
