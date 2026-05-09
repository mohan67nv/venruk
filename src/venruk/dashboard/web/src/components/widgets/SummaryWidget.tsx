"use client";

import React from "react";

interface SummaryWidgetProps {
  title: string;
  body: React.ReactNode;
}

export default function SummaryWidget({ title, body }: SummaryWidgetProps) {
  return (
    <div className="glass-panel" style={{ padding: "1.25rem" }}>
      <div className="text-sm font-semibold" style={{ marginBottom: "0.75rem" }}>
        {title}
      </div>
      <div className="text-sm text-muted">{body}</div>
    </div>
  );
}
