"use client";

import React, { memo } from "react";

import type { BatchAWidgetProps, EngineeringBriefDTO } from "@/lib/dtos/batch-a";

function EngineeringBriefWidget({ dto, profile }: BatchAWidgetProps<EngineeringBriefDTO>) {
  const showCommand = profile === "developer" && dto.fix_command;
  // Body: skip the next_action line (it's already in the next-action bar) and cap at 2 lines
  const bodyLines = (dto.body ?? [])
    .filter((line) => line && !line.startsWith("Fix path:"))
    .slice(0, 2);

  return (
    <section
      className="engineering-brief-hero glass-panel"
      aria-labelledby="engineering-brief-heading"
    >
      <p className="engineering-brief-kicker text-xs text-muted">{dto.kicker ?? "Engineering brief"}</p>
      <h2 id="engineering-brief-heading" className="engineering-brief-headline">
        {dto.headline}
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
