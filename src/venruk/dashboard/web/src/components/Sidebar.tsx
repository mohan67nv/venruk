"use client";

import React, { useEffect, useState } from "react";
import type { TabRegistration } from "@/lib/types";

interface SidebarProps {
  activeTab: string;
  onTabChange: (tabId: string) => void;
}

export default function Sidebar({ activeTab, onTabChange }: SidebarProps) {
  const [tabs, setTabs] = useState<TabRegistration[]>([]);

  useEffect(() => {
    fetch("/api/workspace/dashboards")
      .then((res) => res.json())
      .then((data) => setTabs(data.tabs ?? []))
      .catch(() => setTabs([]));
  }, []);

  return (
    <aside
      style={{
        width: "260px",
        borderRight: "1px solid var(--border-default)",
        padding: "1.5rem",
        display: "flex",
        flexDirection: "column",
      }}
    >
      <div className="flex items-center gap-2" style={{ marginBottom: "2rem" }}>
        <div
          style={{
            width: "32px",
            height: "32px",
            borderRadius: "8px",
            background: "var(--primary-default)",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
          }}
        >
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M22 12h-4l-3 9L9 3l-3 9H2" />
          </svg>
        </div>
        <span className="font-bold text-lg">Venruk</span>
      </div>

      <nav style={{ display: "flex", flexDirection: "column", gap: "0.5rem" }}>
        {tabs.map((tab) => (
          <SidebarLink
            key={tab.id}
            active={tab.id === activeTab}
            onClick={() => onTabChange(tab.id)}
          >
            {tab.label}
          </SidebarLink>
        ))}
      </nav>

      <div
        style={{
          marginTop: "auto",
          padding: "1rem",
          background: "var(--bg-surface)",
          borderRadius: "8px",
          border: "1px solid var(--border-default)",
        }}
      >
        <div className="text-xs text-muted" style={{ marginBottom: "0.5rem" }}>
          FACE PROJECTIONS
        </div>
        <div className="text-sm font-semibold">ScanReport-driven shell</div>
      </div>
    </aside>
  );
}

function SidebarLink({
  children,
  active = false,
  onClick,
}: {
  children: React.ReactNode;
  active?: boolean;
  onClick: () => void;
}) {
  const bg = active ? "var(--bg-surface-active)" : "transparent";
  const color = active ? "var(--text-default)" : "var(--text-muted)";

  return (
    <button
      type="button"
      onClick={onClick}
      style={{
        display: "flex",
        alignItems: "center",
        gap: "0.75rem",
        padding: "0.5rem 0.75rem",
        borderRadius: "6px",
        background: bg,
        color,
        transition: "all var(--transition-fast)",
        fontSize: "0.875rem",
        fontWeight: active ? 600 : 500,
        border: "none",
        textAlign: "left",
        width: "100%",
      }}
    >
      {children}
    </button>
  );
}
