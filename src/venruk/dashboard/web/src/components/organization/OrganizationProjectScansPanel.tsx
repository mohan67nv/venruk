"use client";

import Link from "next/link";
import React from "react";

import {
  organizationProjectListHref,
  organizationProjectOverviewHref,
} from "@/lib/organization-project-routes";
import EmptyState from "@/vds/primitives/EmptyState";

/** M016 placeholder — full scan history table ships in K-06. */
export default function OrganizationProjectScansPanel({ repoId }: { repoId: string }) {
  return (
    <div style={{ display: "grid", gap: "var(--space-3)" }}>
      <nav aria-label="Breadcrumb" className="text-xs text-muted">
        <ol style={{ display: "flex", flexWrap: "wrap", gap: "0.35rem", listStyle: "none", margin: 0, padding: 0 }}>
          <li>
            <Link href="/organization">Organization</Link>
          </li>
          <li aria-hidden="true">›</li>
          <li>
            <Link href={organizationProjectListHref()}>Projects</Link>
          </li>
          <li aria-hidden="true">›</li>
          <li>
            <Link href={organizationProjectOverviewHref(repoId)}>{repoId}</Link>
          </li>
          <li aria-hidden="true">›</li>
          <li>
            <span aria-current="page">Scan history</span>
          </li>
        </ol>
      </nav>
      <EmptyState
        title="Scan history"
        description="Per-project scan timeline and grade history — Wave 1 K-06 (M016)."
      />
    </div>
  );
}
