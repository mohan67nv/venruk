import React from "react";

export interface TooltipProps {
  label: string;
  children: React.ReactNode;
  className?: string;
}

export default function Tooltip({ label, children, className }: TooltipProps) {
  return (
    <span className={`vds-tooltip${className ? ` ${className}` : ""}`}>
      {children}
      <span role="tooltip" className="vds-tooltip__content">
        {label}
      </span>
    </span>
  );
}
