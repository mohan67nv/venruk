"use client";

import React, { memo } from "react";

import type { BatchAWidgetProps, EngineeringBriefDTO } from "@/lib/dtos/batch-a";
import { briefGreetingsFromLastScan } from "@/lib/time-aware-kicker";

function EngineeringBriefWidget({ dto, profile }: BatchAWidgetProps<EngineeringBriefDTO>) {
  const showCommand = profile === "developer" && dto.fix_command;
  // body[] contains only supporting context lines (never next_action)
  const bodyLines = (dto.body ?? []).slice(0, 2);
  const { kicker, headline } = briefGreetingsFromLastScan(dto.headline, dto.last_scan_at);

  return (
    <section
      className="engineering-brief-hero glass-panel"
      aria-labelledby="engineering-brief-heading"
    >
      <p className="engineering-brief-kicker text-xs text-muted">{kicker}</p>
      <h2 id="engineering-brief-heading" className="engineering-brief-headline">
        {headline}
      </h2>
      {dto.priority_reason ? (
        <p className="engineering-brief-why text-sm text-muted">{dto.priority_reason}</p>
      ) : null}
      {bodyLines.map((line, index) => (
        <p key={index} className="engineering-brief-line text-sm text-muted">
          {line}
        </p>
      ))}
      {dto.next_action ? (
        <div className="engineering-brief-next" role="status">
          <p className="engineering-brief-next-text">{dto.next_action}</p>
        </div>
      ) : null}
      {showCommand ? (
        <code className="engineering-brief-command text-xs">{dto.fix_command}</code>
      ) : null}
    </section>
  );
}

export default memo(EngineeringBriefWidget);
