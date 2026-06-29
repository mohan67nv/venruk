import React from "react";

interface SkeletonProps {
  lines?: number;
  className?: string;
}

export default function Skeleton({ lines = 3, className }: SkeletonProps) {
  return (
    <div className={`vds-skeleton${className ? ` ${className}` : ""}`} aria-hidden="true">
      {Array.from({ length: lines }).map((_, index) => (
        <div
          key={index}
          className="vds-skeleton-line"
          style={{
            width: index === lines - 1 ? "60%" : "100%",
            height: "0.75rem",
            marginBottom: "0.5rem",
            borderRadius: "4px",
            background: "var(--bg-surface-active)",
          }}
        />
      ))}
    </div>
  );
}
