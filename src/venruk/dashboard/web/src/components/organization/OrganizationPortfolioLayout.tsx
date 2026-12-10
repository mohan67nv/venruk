"use client";

import React, { memo } from "react";

import WidgetRenderer from "@/components/widgets/WidgetRenderer";
import type { Density, ReportProfile, ViewDTO, WidgetDTO } from "@/lib/types";
import { widgetId } from "@/components/widgets/batch-a/shared";

const PORTFOLIO_ORDER = [
  "fleet-health",
  "repository-ranking",
  "portfolio-trend",
  "benchmark-against-fleet",
] as const;

interface OrganizationPortfolioLayoutProps {
  widgets: WidgetDTO[];
  profile: ReportProfile;
  density: Density;
}

function pick(widgets: WidgetDTO[], id: string): WidgetDTO | undefined {
  return widgets.find((widget) => widgetId(widget as Record<string, unknown>) === id);
}

/** M010 portfolio composition — KPI strip, map+attention, trends, benchmark. */
function OrganizationPortfolioLayout({ widgets, profile, density }: OrganizationPortfolioLayoutProps) {
  const health = pick(widgets, "fleet-health");
  const ranking = pick(widgets, "repository-ranking");
  const trend = pick(widgets, "portfolio-trend");
  const benchmark = pick(widgets, "benchmark-against-fleet");
  const rest = widgets.filter(
    (widget) => !PORTFOLIO_ORDER.includes(widgetId(widget as Record<string, unknown>) as (typeof PORTFOLIO_ORDER)[number]),
  );

  return (
    <section className="org-portfolio-layout mock-fidelity-enter" aria-label="Organization portfolio">
      <header className="org-portfolio-layout__header">
        <div>
          <h2 className="text-xl font-bold" style={{ margin: 0 }}>
            Organization
          </h2>
          <p className="text-muted" style={{ marginTop: "var(--space-1)" }}>
            Portfolio · Fleet · Multi-repo intelligence
          </p>
        </div>
        <span className="org-live-pill">
          <i /> Live
        </span>
      </header>

      {health ? (
        <div className="org-portfolio-layout__kpis">
          <WidgetRenderer widget={health} profile={profile} density={density} />
        </div>
      ) : null}

      <div className="org-portfolio-layout__main">
        {ranking ? <WidgetRenderer widget={ranking} profile={profile} density={density} /> : null}
      </div>

      <div className="org-portfolio-layout__bottom">
        {trend ? <WidgetRenderer widget={trend} profile={profile} density={density} /> : null}
        {benchmark ? <WidgetRenderer widget={benchmark} profile={profile} density={density} /> : null}
      </div>

      {rest.length ? (
        <div className="dashboard-widget-grid">
          {rest.map((widget) => (
            <WidgetRenderer
              key={widgetId(widget as Record<string, unknown>) || String(widget.id)}
              widget={widget}
              profile={profile}
              density={density}
            />
          ))}
        </div>
      ) : null}
    </section>
  );
}

export function splitFleetWidgets(view: ViewDTO): {
  heroWidgets: WidgetDTO[];
  bodyWidgets: WidgetDTO[];
} {
  const heroSet = new Set<string>(PORTFOLIO_ORDER);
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

export default memo(OrganizationPortfolioLayout);
