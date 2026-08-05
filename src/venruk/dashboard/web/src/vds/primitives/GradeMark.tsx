"use client";

import React from "react";

interface GradeMarkProps {
  grade: string;
  size?: number;
  className?: string;
}

function gradeTone(grade: string): string {
  const g = grade.trim().toUpperCase().charAt(0);
  if (g === "A") return "var(--success, #30d158)";
  if (g === "B") return "var(--primary-default, #5ac8fa)";
  if (g === "C") return "var(--warning, #ffd60a)";
  return "var(--danger, #ff453a)";
}

/** Hexagonal grade mark used on portfolio map tiles (M010). */
export default function GradeMark({ grade, size = 40, className = "" }: GradeMarkProps) {
  const color = gradeTone(grade || "—");
  return (
    <div
      className={`vds-grade-mark ${className}`.trim()}
      style={
        {
          width: size,
          height: size,
          ["--grade-color" as string]: color,
        } as React.CSSProperties
      }
      aria-label={`Grade ${grade}`}
    >
      <span>{(grade || "—").toString().slice(0, 1).toUpperCase()}</span>
    </div>
  );
}
