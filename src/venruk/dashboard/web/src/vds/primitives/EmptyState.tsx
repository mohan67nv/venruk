import React from "react";

interface EmptyStateProps {
  title: string;
  description?: string;
  className?: string;
}

export default function EmptyState({ title, description, className }: EmptyStateProps) {
  return (
    <div className={`vds-empty-state${className ? ` ${className}` : ""}`} role="status">
      <div className="font-semibold">{title}</div>
      {description ? <div className="text-sm text-muted">{description}</div> : null}
    </div>
  );
}
