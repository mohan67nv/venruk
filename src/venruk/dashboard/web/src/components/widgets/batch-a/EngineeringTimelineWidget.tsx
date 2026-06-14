"use client";

import React, { memo } from "react";

import type { BatchAWidgetProps, EngineeringTimelineDTO } from "@/lib/dtos/batch-a";
import WidgetFrame from "@/vds/primitives/WidgetFrame";

const EVENT_COLORS: Record<string, string> = {
  scan: "#24b47e",
  policy: "#BA7517",
  security: "#E24B4A",
  debt: "#1D9E75",
  architecture: "#534AB7",
};

function formatWhen(at: string): string {
  const parsed = Date.parse(at);
  if (Number.isNaN(parsed)) {
    return at;
  }
  return new Date(parsed).toLocaleString(undefined, {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

function EngineeringTimelineWidget({ dto }: BatchAWidgetProps<EngineeringTimelineDTO>) {
  const events = dto.events ?? [];
  return (
    <WidgetFrame title="Engineering Timeline" subtitle={`${dto.count ?? events.length} recent events`}>
      <ul className="engineering-timeline-list">
        {events.map((event, index) => (
          <li key={`${event.at}-${index}`} className="engineering-timeline-item">
            <span className="engineering-timeline-time">{formatWhen(event.at)}</span>
            <span
              className="engineering-timeline-dot"
              style={{ background: EVENT_COLORS[event.type] ?? "#888780" }}
              aria-hidden="true"
            />
            <span className="engineering-timeline-label">{event.label}</span>
          </li>
        ))}
      </ul>
      <button type="button" className="engineering-timeline-more">
        View full history →
      </button>
    </WidgetFrame>
  );
}

export default memo(EngineeringTimelineWidget);
