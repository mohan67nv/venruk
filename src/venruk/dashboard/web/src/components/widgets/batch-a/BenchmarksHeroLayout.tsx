"use client";

import React, { memo } from "react";

import WidgetRenderer from "@/components/widgets/WidgetRenderer";
import { BENCHMARKS_HERO_WIDGET_IDS } from "@/lib/widget-registry";
import type { Density, ReportProfile, ViewDTO, WidgetDTO } from "@/lib/types";

import { widgetId } from "./shared";

interface BenchmarksHeroLayoutProps {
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

/** M029 — Benchmarks mode hero shell. */
function BenchmarksHeroLayout({ widgets, profile, density }: BenchmarksHeroLayoutProps) {
  const benchmark = pickWidget(widgets, "benchmark");
  const fleet = pickWidget(widgets, "benchmark-against-fleet");
  const kpi = pickWidget(widgets, "kpi-widget");

  return (
    <section
      aria-label="Benchmarks hero"
      className="dashboard-benchmarks-hero"
      style={{ display: "grid", gap: "1rem", marginBottom: "1.5rem", minWidth: 0 }}
    >
      {benchmark ? <HeroCell widget={benchmark} profile={profile} density={density} /> : null}
      <div className="dashboard-hero-row">
        {fleet ? <HeroCell widget={fleet} profile={profile} density={density} /> : null}
        {kpi ? <HeroCell widget={kpi} profile={profile} density={density} /> : null}
      </div>
    </section>
  );
}

export function splitBenchmarksWidgets(view: ViewDTO): {
  heroWidgets: WidgetDTO[];
  bodyWidgets: WidgetDTO[];
} {
  const heroSet = new Set<string>(BENCHMARKS_HERO_WIDGET_IDS);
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

export default memo(BenchmarksHeroLayout);
