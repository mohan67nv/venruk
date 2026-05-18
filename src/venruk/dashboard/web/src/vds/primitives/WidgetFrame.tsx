import React from "react";

interface WidgetFrameProps {
  title?: string;
  subtitle?: string;
  children: React.ReactNode;
  className?: string;
}

export default function WidgetFrame({ title, subtitle, children, className }: WidgetFrameProps) {
  return (
    <section
      className={`glass-panel vds-widget-frame${className ? ` ${className}` : ""}`}
      style={{ padding: "1.25rem", minHeight: "120px", minWidth: 0, maxWidth: "100%" }}
    >
      {title ? (
        <header className="text-sm text-muted" style={{ marginBottom: "0.75rem" }}>
          <div>{title}</div>
          {subtitle ? <div className="text-xs" style={{ marginTop: "0.15rem" }}>{subtitle}</div> : null}
        </header>
      ) : null}
      {children}
    </section>
  );
}
