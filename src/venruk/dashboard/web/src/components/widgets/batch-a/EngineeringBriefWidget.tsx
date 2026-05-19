"use client";

import React, { memo } from "react";

import type { BatchAWidgetProps, EngineeringBriefDTO } from "@/lib/dtos/batch-a";

function EngineeringBriefWidget({ dto, profile }: BatchAWidgetProps<EngineeringBriefDTO>) {
  const nextAction = dto.next_action ?? dto.body[1] ?? "";
  const showCommand = profile === "developer" && dto.fix_command;

  return (
    <section
      className="engineering-brief-hero glass-panel"
      aria-labelledby="engineering-brief-heading"
    >
      <p className="engineering-brief-kicker text-xs text-muted">Morning brief</p>
      <h2 id="engineering-brief-heading" className="engineering-brief-headline">
        {dto.headline}
      </h2>
      {dto.priority_reason ? (
        <p className="engineering-brief-why text-sm text-muted">{dto.priority_reason}</p>
      ) : null}
      {dto.body.map((line, index) => (
        <p key={index} className="engineering-brief-line text-sm text-muted">
          {line}
        </p>
      ))}
      {nextAction ? (
        <div className="engineering-brief-next" role="status">
          <span className="text-xs text-muted">Next action</span>
          <p className="text-base font-semibold">{nextAction}</p>
        </div>
      ) : null}
      {showCommand ? (
        <code className="engineering-brief-command text-xs">{dto.fix_command}</code>
      ) : null}
    </section>
  );
}

export default memo(EngineeringBriefWidget);
