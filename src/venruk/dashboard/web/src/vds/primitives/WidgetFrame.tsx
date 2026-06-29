import React from "react";

interface WidgetFrameProps {
  title?: string;
  children: React.ReactNode;
  className?: string;
}

export default function WidgetFrame({ title, children, className }: WidgetFrameProps) {
  return (
    <section
      className={`glass-panel vds-widget-frame${className ? ` ${className}` : ""}`}
      style={{ padding: "1.25rem", minHeight: "120px" }}
    >
      {title ? (
        <header className="text-sm text-muted" style={{ marginBottom: "0.75rem" }}>
          {title}
        </header>
      ) : null}
      {children}
    </section>
  );
}
