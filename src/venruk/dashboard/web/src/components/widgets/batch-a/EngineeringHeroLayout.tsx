"use client";

import React, { memo } from "react";

import WidgetRenderer from "@/components/widgets/WidgetRenderer";
import { ENGINEERING_HERO_WIDGET_IDS } from "@/lib/widget-registry";
import type { Density, ReportProfile, ViewDTO, WidgetDTO } from "@/lib/types";

import { widgetId } from "./shared";

interface EngineeringHeroLayoutProps {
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

function EngineeringHeroLayout({ widgets, profile, density }: EngineeringHeroLayoutProps) {
  const brief = pickWidget(widgets, "engineering-brief");
  const queue = pickWidget(widgets, "decision-queue");
  const delta = pickWidget(widgets, "risk-delta");
  const strip = pickWidget(widgets, "indicator-strip");

  return (
    <section
      aria-label="Engineering hero"
      style={{ display: "grid", gap: "1rem", marginBottom: "1.5rem", minWidth: 0 }}
    >
      {brief ? <HeroCell widget={brief} profile={profile} density={density} /> : null}
      <div className="dashboard-hero-row">
        {queue ? <HeroCell widget={queue} profile={profile} density={density} /> : null}
        {delta ? <HeroCell widget={delta} profile={profile} density={density} /> : null}
      </div>
      {strip ? <HeroCell widget={strip} profile={profile} density={density} /> : null}
    </section>
  );
}

export function splitEngineeringWidgets(view: ViewDTO): {
  heroWidgets: WidgetDTO[];
  bodyWidgets: WidgetDTO[];
} {
  const heroSet = new Set<string>(ENGINEERING_HERO_WIDGET_IDS);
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

export default memo(EngineeringHeroLayout);
