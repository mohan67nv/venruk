"use client";

import React, { memo } from "react";

import WidgetRenderer from "@/components/widgets/WidgetRenderer";
import { SECURITY_HERO_WIDGET_IDS } from "@/lib/widget-registry";
import type { Density, ReportProfile, ViewDTO, WidgetDTO } from "@/lib/types";

import { widgetId } from "./shared";

interface SecurityHeroLayoutProps {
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

function SecurityHeroLayout({ widgets, profile, density }: SecurityHeroLayoutProps) {
  const brief = pickWidget(widgets, "security-brief");
  const reachability = pickWidget(widgets, "security-reachability");
  const distribution = pickWidget(widgets, "risk-distribution");

  return (
    <section
      aria-label="Security hero"
      style={{ display: "grid", gap: "1rem", marginBottom: "1.5rem", minWidth: 0 }}
    >
      {brief ? <HeroCell widget={brief} profile={profile} density={density} /> : null}
      <div className="dashboard-hero-row">
        {reachability ? <HeroCell widget={reachability} profile={profile} density={density} /> : null}
        {distribution ? <HeroCell widget={distribution} profile={profile} density={density} /> : null}
      </div>
    </section>
  );
}

export function splitSecurityWidgets(view: ViewDTO): {
  heroWidgets: WidgetDTO[];
  bodyWidgets: WidgetDTO[];
} {
  const heroSet = new Set<string>(SECURITY_HERO_WIDGET_IDS);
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

export default memo(SecurityHeroLayout);
