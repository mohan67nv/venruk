"use client";

import React, { memo } from "react";

import WidgetRenderer from "@/components/widgets/WidgetRenderer";
import type { Density, ReportProfile, WidgetDTO } from "@/lib/types";

import { widgetId } from "./shared";

interface ExecutiveHeroLayoutProps {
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

function ExecutiveHeroLayout({ widgets, profile, density }: ExecutiveHeroLayoutProps) {
  const summary = pickWidget(widgets, "executive-summary");
  const kpi = pickWidget(widgets, "executive-kpi-strip");
  const risk = pickWidget(widgets, "executive-risk-posture");
  const decisions = pickWidget(widgets, "executive-decisions");

  return (
    <section
      aria-label="Executive hero"
      style={{ display: "grid", gap: "1rem", marginBottom: "1.5rem", minWidth: 0 }}
    >
      {summary ? <HeroCell widget={summary} profile={profile} density={density} /> : null}
      <div className="dashboard-hero-row">
        {kpi ? <HeroCell widget={kpi} profile={profile} density={density} /> : null}
        {risk ? <HeroCell widget={risk} profile={profile} density={density} /> : null}
      </div>
      {decisions ? <HeroCell widget={decisions} profile={profile} density={density} /> : null}
    </section>
  );
}

export default memo(ExecutiveHeroLayout);
