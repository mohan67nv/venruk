"use client";

import React, { useEffect, useState } from "react";
import type { TabRegistration, ViewDTO } from "@/lib/types";
import { isViewKind } from "@/lib/types";
import WidgetRenderer from "@/components/widgets/WidgetRenderer";

interface DashboardShellProps {
  activeTab: string;
  onTabChange: (tabId: string) => void;
  children?: React.ReactNode;
}

export default function DashboardShell({
  activeTab,
  onTabChange,
  children,
}: DashboardShellProps) {
  const [tabs, setTabs] = useState<TabRegistration[]>([]);
  const [view, setView] = useState<ViewDTO | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetch("/api/workspace/dashboards")
      .then((res) => res.json())
      .then((data) => setTabs(data.tabs ?? []))
      .catch(() => setTabs([]));
  }, []);

  useEffect(() => {
    const tab = tabs.find((t) => t.id === activeTab) ?? tabs[0];
    if (!tab) {
      setLoading(false);
      return;
    }
    if (!isViewKind(tab.view_kind)) {
      setView(null);
      setLoading(false);
      return;
    }
    const viewKind = tab.view_kind;
    setLoading(true);
    fetch(`/api/workspace/view/${viewKind}`)
      .then((res) => res.json())
      .then((data) => setView(data.view ?? null))
      .catch(() => setView(null))
      .finally(() => setLoading(false));
  }, [activeTab, tabs]);

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "1.5rem", width: "100%" }}>
      <div className="flex gap-2" style={{ flexWrap: "wrap" }}>
        {tabs.map((tab) => (
          <button
            key={tab.id}
            className={tab.id === activeTab ? "btn btn-primary" : "btn btn-secondary"}
            onClick={() => onTabChange(tab.id)}
            type="button"
          >
            {tab.label}
          </button>
        ))}
      </div>

      {children}

      {loading ? (
        <div className="text-muted">Loading projection…</div>
      ) : view ? (
        <>
          <h2 className="text-xl font-semibold">{view.title}</h2>
          <div
            style={{
              display: "grid",
              gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))",
              gap: "1rem",
            }}
          >
            {view.widgets.map((widget, index) => (
              <WidgetRenderer key={`${widget.id ?? widget.type}-${index}`} widget={widget} />
            ))}
          </div>
        </>
      ) : (
        <div className="text-muted">No projection available for this tab.</div>
      )}
    </div>
  );
}
