"use client";

import React, { useId, useState } from "react";

export interface TabItem {
  id: string;
  label: string;
  panel: React.ReactNode;
}

export interface TabsProps {
  items: TabItem[];
  defaultTabId?: string;
  ariaLabel?: string;
}

export default function Tabs({ items, defaultTabId, ariaLabel = "Sections" }: TabsProps) {
  const baseId = useId();
  const [activeId, setActiveId] = useState(defaultTabId ?? items[0]?.id ?? "");

  return (
    <div className="vds-tabs">
      <div role="tablist" aria-label={ariaLabel} className="vds-tabs__list">
        {items.map((item) => (
          <button
            key={item.id}
            type="button"
            role="tab"
            id={`${baseId}-tab-${item.id}`}
            aria-selected={activeId === item.id}
            aria-controls={`${baseId}-panel-${item.id}`}
            className="vds-tabs__trigger"
            onClick={() => setActiveId(item.id)}
          >
            {item.label}
          </button>
        ))}
      </div>
      {items.map((item) => (
        <div
          key={item.id}
          role="tabpanel"
          id={`${baseId}-panel-${item.id}`}
          aria-labelledby={`${baseId}-tab-${item.id}`}
          hidden={activeId !== item.id}
        >
          {item.panel}
        </div>
      ))}
    </div>
  );
}
