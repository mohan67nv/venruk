"use client";

import React, { memo } from "react";

import WidgetRenderer from "@/components/widgets/WidgetRenderer";
import { TRENDS_HERO_WIDGET_IDS } from "@/lib/widget-registry";
import type { Density, ReportProfile, ViewDTO, WidgetDTO } from "@/lib/types";

import { widgetId } from "./shared";

interface TrendsHeroLayoutProps {
  widgets: WidgetDTO[];
  profile: ReportProfile;
  density: Density;
}

function pickWidget(widgets: WidgetDTO[], targetId: string): WidgetDTO | undefined {
  return widgets.find((widget) => widgetId(widget as Record<string, unknown>) === targetId);
}

function HeroCell({
  widget,
  profile,
  density,
}: {
  widget: WidgetDTO;
  profile: ReportProfile;
  density: Density;
}) {
  return (
    <div className="dashboard-widget-cell">
      <WidgetRenderer widget={widget} profile={profile} density={density} />
    </div>
  );
}

/** M018 — Trends mode hero shell. */
function TrendsHeroLayout({ widgets, profile, density }: TrendsHeroLayoutProps) {
  const trendChart = pickWidget(widgets, "trend-chart");
  const sparkline = pickWidget(widgets, "trend-sparkline");
  const vulnerability = pickWidget(widgets, "vulnerability-trend");

  return (
    <section
      aria-label="Trends hero"
      className="dashboard-trends-hero"
      style={{ display: "grid", gap: "1rem", marginBottom: "1.5rem", minWidth: 0 }}
    >
      {trendChart ? <HeroCell widget={trendChart} profile={profile} density={density} /> : null}
      <div className="dashboard-hero-row">
        {sparkline ? <HeroCell widget={sparkline} profile={profile} density={density} /> : null}
        {vulnerability ? <HeroCell widget={vulnerability} profile={profile} density={density} /> : null}
      </div>
    </section>
  );
}

export function splitTrendsWidgets(view: ViewDTO): {
  heroWidgets: WidgetDTO[];
  bodyWidgets: WidgetDTO[];
} {
  const heroSet = new Set<string>(TRENDS_HERO_WIDGET_IDS);
  const heroWidgets: WidgetDTO[] = [];
  const bodyWidgets: WidgetDTO[] = [];
  for (const widget of view.widgets) {
    const id = widgetId(widget as Record<string, unknown>);
    if (heroSet.has(id)) {
      heroWidgets.push(widget);
    } else {
      bodyWidgets.push(widget);
    }
  }
  return { heroWidgets, bodyWidgets };
}

export default memo(TrendsHeroLayout);
