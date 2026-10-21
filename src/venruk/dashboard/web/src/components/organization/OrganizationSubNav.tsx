"use client";

import Link from "next/link";
import React from "react";

import {
  organizationSubviewPath,
  type OrganizationSubview,
} from "@/lib/organization-workspace";

interface OrganizationSubNavProps {
  activeSubview: OrganizationSubview;
  visibleSubviews: readonly OrganizationSubview[];
}

const TABS: Array<{ id: OrganizationSubview; label: string }> = [
  { id: "portfolio", label: "Portfolio" },
  { id: "projects", label: "Projects" },
  { id: "people", label: "People" },
  { id: "reports", label: "Reports" },
];

export default function OrganizationSubNav({
  activeSubview,
  visibleSubviews,
}: OrganizationSubNavProps) {
  const tabs = TABS.filter((tab) => visibleSubviews.includes(tab.id));
  if (tabs.length === 0) {
    return null;
  }

  return (
    <nav
      aria-label="Organization workspace views"
      className="engineering-subnav"
      style={{
        display: "flex",
        flexWrap: "wrap",
        gap: "0.35rem",
        marginBottom: "var(--space-2)",
      }}
    >
      {tabs.map((tab) => {
        const active = tab.id === activeSubview;
        return (
          <Link
            key={tab.id}
            href={organizationSubviewPath(tab.id)}
            className="workspace-topbar-meta-action"
            aria-current={active ? "page" : undefined}
            style={{
              textDecoration: "none",
              fontWeight: active ? 600 : 400,
              borderBottom: active ? "2px solid var(--primary-default)" : "2px solid transparent",
              borderRadius: 0,
              padding: "0.25rem 0.5rem",
              color: "inherit",
            }}
          >
            {tab.label}
          </Link>
        );
      })}
    </nav>
  );
}
