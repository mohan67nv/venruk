"use client";

import React, { useId, useMemo } from "react";

interface SparklineProps {
  values: number[];
  width?: number;
  height?: number;
  tone?: "up" | "down" | "neutral";
  className?: string;
}

/** SVG sparkline with stroke-draw animation. */
export default function Sparkline({
  values,
  width = 72,
  height = 28,
  tone = "neutral",
  className = "",
}: SparklineProps) {
  const id = useId();
  const path = useMemo(() => {
    if (!values.length) return "";
    const min = Math.min(...values);
    const max = Math.max(...values);
    const span = max - min || 1;
    return values
      .map((value, index) => {
        const x = values.length === 1 ? width / 2 : (index / (values.length - 1)) * width;
        const y = height - ((value - min) / span) * (height - 4) - 2;
        return `${index === 0 ? "M" : "L"}${x.toFixed(1)} ${y.toFixed(1)}`;
      })
      .join(" ");
  }, [height, values, width]);

  const stroke =
    tone === "up"
      ? "var(--success, #30d158)"
      : tone === "down"
        ? "var(--danger, #ff453a)"
        : "var(--primary-default, #5ac8fa)";

  if (!path) {
    return <span className={`text-muted text-sm ${className}`}>—</span>;
  }

  return (
    <svg
      className={`vds-sparkline ${className}`.trim()}
      width={width}
      height={height}
      viewBox={`0 0 ${width} ${height}`}
      aria-hidden="true"
    >
      <defs>
        <linearGradient id={`${id}-fade`} x1="0" y1="0" x2="1" y2="0">
          <stop offset="0%" stopColor={stroke} stopOpacity="0.15" />
          <stop offset="100%" stopColor={stroke} stopOpacity="0.9" />
        </linearGradient>
      </defs>
      <path
        d={path}
        fill="none"
        stroke={`url(#${id}-fade)`}
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
        className="vds-sparkline__path"
      />
    </svg>
  );
}
