"use client";

import Link from "next/link";
import React, { useState } from "react";

import "./prototype.css";
import type { PrototypeSegment } from "./prototype-data";
import { SEGMENT_LABELS } from "./prototype-data";
import { DummyContent, ProfileMenu } from "./PrototypeShared";

export function PrototypeShell({
  optionId,
  optionLabel,
  sidebar,
  selection,
  notes,
}: {
  optionId: string;
  optionLabel: string;
  sidebar: (segment: PrototypeSegment, onSelect: (label: string) => void) => React.ReactNode;
  selection: string;
  notes?: string;
}) {
  const [segment, setSegment] = useState<PrototypeSegment>("medium");
  const [selectionLabel, setSelectionLabel] = useState(selection);

  return (
    <div className="sidebar-prototype-root">
      <div className="sidebar-prototype-banner">
        Temporary sidebar prototype — not connected to production dashboard. Delete after nav
        finalization.
      </div>
      <header className="sidebar-prototype-header">
        <div className="sidebar-prototype-header-left">
          <h1>{optionLabel}</h1>
          <Link href="/sidebar-prototypes/">← All prototypes</Link>
        </div>
        <div className="sidebar-prototype-segments" role="tablist" aria-label="Customer segment">
          {(Object.keys(SEGMENT_LABELS) as PrototypeSegment[]).map((key) => (
            <button
              key={key}
              type="button"
              role="tab"
              aria-selected={segment === key}
              className={`sidebar-prototype-segment${
                segment === key ? " sidebar-prototype-segment--active" : ""
              }`}
              onClick={() => {
                setSegment(key);
                setSelectionLabel(selection);
              }}
            >
              {SEGMENT_LABELS[key]}
            </button>
          ))}
        </div>
        <ProfileMenu />
      </header>
      <div className="sidebar-prototype-body">
        <React.Fragment key={segment}>{sidebar(segment, setSelectionLabel)}</React.Fragment>
        <main className="sidebar-prototype-main">
          <DummyContent
            optionLabel={optionLabel}
            selection={selectionLabel}
            segment={SEGMENT_LABELS[segment]}
            notes={notes}
          />
          <p style={{ marginTop: "1rem", fontSize: "0.75rem", color: "var(--text-muted)" }}>
            Route: /sidebar-prototypes/{optionId}
          </p>
        </main>
      </div>
    </div>
  );
}
