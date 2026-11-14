"use client";

import React, { useMemo, useState } from "react";

import WidgetRenderer from "@/components/widgets/WidgetRenderer";
import type { Density, ReportProfile, WidgetDTO } from "@/lib/types";

const VIRTUALIZE_THRESHOLD = 12;
const PAGE_SIZE = 8;

interface VirtualizedWidgetGridProps {
  widgets: WidgetDTO[];
  profile: ReportProfile;
  density: Density;
}

export default function VirtualizedWidgetGrid({
  widgets,
  profile,
  density,
}: VirtualizedWidgetGridProps) {
  const [visibleCount, setVisibleCount] = useState(
    widgets.length > VIRTUALIZE_THRESHOLD ? PAGE_SIZE : widgets.length,
  );

  const visibleWidgets = useMemo(
    () => widgets.slice(0, visibleCount),
    [visibleCount, widgets],
  );

  const hasMore = visibleCount < widgets.length;

  return (
    <div style={{ display: "grid", gap: "1rem" }}>
      <div className="dashboard-widget-grid">
        {visibleWidgets.map((widget, index) => (
          <div key={`${widget.id ?? widget.type}-${index}`} className="dashboard-widget-cell">
            <WidgetRenderer widget={widget} profile={profile} density={density} />
          </div>
        ))}
      </div>
      {hasMore ? (
        <button
          type="button"
          className="workspace-topbar-meta-action"
          onClick={() => setVisibleCount((count) => Math.min(widgets.length, count + PAGE_SIZE))}
          style={{ alignSelf: "center" }}
        >
          Show more widgets ({widgets.length - visibleCount} remaining)
        </button>
      ) : null}
    </div>
  );
}
