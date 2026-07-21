"use client";

import React from "react";

import type { PlatformWorkspaceId } from "@/lib/workspace-platform-routes";
import { getPlatformWorkspace } from "@/lib/workspace-platform-routes";

interface WorkspaceBreadcrumbsProps {
  platformId: PlatformWorkspaceId;
  modeLabel?: string;
}

export default function WorkspaceBreadcrumbs({ platformId, modeLabel }: WorkspaceBreadcrumbsProps) {
  const platform = getPlatformWorkspace(platformId);
  const crumbs = [platform.label];
  if (modeLabel && platformId === "engineering") {
    crumbs.push(modeLabel);
  }

  return (
    <nav aria-label="Breadcrumb" className="workspace-breadcrumbs text-xs text-muted">
      <ol
        style={{
          display: "flex",
          flexWrap: "wrap",
          gap: "0.35rem",
          listStyle: "none",
          margin: 0,
          padding: 0,
        }}
      >
        {crumbs.map((crumb, index) => (
          <li key={crumb} style={{ display: "inline-flex", alignItems: "center", gap: "0.35rem" }}>
            {index > 0 ? <span aria-hidden="true">/</span> : null}
            <span aria-current={index === crumbs.length - 1 ? "page" : undefined}>{crumb}</span>
          </li>
        ))}
      </ol>
    </nav>
  );
}
