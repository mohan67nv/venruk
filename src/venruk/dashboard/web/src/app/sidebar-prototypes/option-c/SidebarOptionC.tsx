"use client";

import React, { useState } from "react";

import {
  WORKSPACE_RAIL_ITEMS,
  contextForWorkspace,
  filterNavItems,
  type PrototypeSegment,
} from "../prototype-data";
import { NavButton, PowerUserStrip, iconForNav } from "../PrototypeShared";

function WorkspaceList({
  items,
  activeId,
  compact,
  onHover,
  onPick,
}: {
  items: { id: string; label: string }[];
  activeId: string | null;
  compact?: boolean;
  onHover?: (id: string | null) => void;
  onPick: (id: string, label: string) => void;
}) {
  return (
    <>
      {items.map((item) => (
        <NavButton
          key={item.id}
          label={item.label}
          icon={iconForNav(item.id)}
          compact={compact}
          active={activeId === item.id}
          onMouseEnter={() => onHover?.(item.id)}
          onClick={() => onPick(item.id, item.label)}
        />
      ))}
    </>
  );
}

function ContextPanel({
  title,
  items,
  hint,
  preview,
  onSelect,
  onHide,
}: {
  title: string;
  items: { id: string; label: string }[];
  hint?: string;
  preview?: boolean;
  onSelect: (label: string) => void;
  onHide: () => void;
}) {
  return (
    <aside
      className={`sidebar-prototype-panel sidebar-prototype-col2${
        preview ? " sidebar-prototype-col2--preview" : ""
      }`}
    >
      <div className="sidebar-prototype-col2-head sidebar-prototype-col2-head--row">
        <div>
          <strong>{title}</strong>
          {hint ? <span>{hint}</span> : null}
        </div>
        <button
          type="button"
          className="sidebar-prototype-col2-hide"
          onClick={onHide}
          title="Hide modes panel"
          aria-label="Hide modes panel"
        >
          Hide
        </button>
      </div>
      <nav className="sidebar-prototype-nav" aria-label={`${title} navigation`}>
        {items.map((item) => (
          <NavButton
            key={item.id}
            label={item.label}
            onClick={() => onSelect(`${title} → ${item.label}`)}
          />
        ))}
      </nav>
      <PowerUserStrip onSelect={onSelect} />
    </aside>
  );
}

export function SidebarOptionC({
  segment,
  onSelect,
}: {
  segment: PrototypeSegment;
  onSelect: (label: string) => void;
}) {
  const workspaceItems = filterNavItems(WORKSPACE_RAIL_ITEMS, segment);
  const defaultId =
    workspaceItems.find((item) => item.id === "engineering")?.id ?? workspaceItems[0]?.id ?? "home";

  const [selectedId, setSelectedId] = useState(defaultId);
  const [hoverId, setHoverId] = useState<string | null>(null);
  const [col1Expanded, setCol1Expanded] = useState(false);
  const [col2Open, setCol2Open] = useState(true);

  const isPreviewing = col1Expanded && hoverId !== null && hoverId !== selectedId;
  const displayId = col1Expanded && hoverId ? hoverId : selectedId;

  const displayLabel =
    workspaceItems.find((item) => item.id === displayId)?.label ?? "Home";
  const contextItems = filterNavItems(contextForWorkspace(displayId), segment);

  const pickWorkspace = (id: string, label: string) => {
    setSelectedId(id);
    setHoverId(null);
    setCol1Expanded(false);
    setCol2Open(true);
    onSelect(label);
  };

  const collapseCol1 = () => {
    setCol1Expanded(false);
    setHoverId(null);
  };

  return (
    <div
      className={`sidebar-prototype-option-c${
        col1Expanded ? " sidebar-prototype-option-c--col1-open" : ""
      }${col2Open ? "" : " sidebar-prototype-option-c--col2-closed"}`}
    >
      <div
        className="sidebar-prototype-rail-zone"
        onMouseEnter={() => setCol1Expanded(true)}
        onMouseLeave={collapseCol1}
      >
        <aside
          className={`sidebar-prototype-panel sidebar-prototype-col1${
            col1Expanded
              ? " sidebar-prototype-col1--expanded"
              : " sidebar-prototype-col1--collapsed"
          }`}
          aria-label="Workspaces"
        >
          {col1Expanded ? (
            <>
              <p className="sidebar-prototype-section-label">Workspaces</p>
              <nav className="sidebar-prototype-nav">
                <WorkspaceList
                  items={workspaceItems}
                  activeId={hoverId ?? selectedId}
                  onHover={setHoverId}
                  onPick={pickWorkspace}
                />
              </nav>
            </>
          ) : (
            <>
              <div className="sidebar-prototype-col1-brand" aria-hidden="true">
                V
              </div>
              <nav className="sidebar-prototype-nav">
                <WorkspaceList
                  items={workspaceItems}
                  activeId={selectedId}
                  compact
                  onPick={pickWorkspace}
                />
              </nav>
            </>
          )}
        </aside>
      </div>

      {col2Open ? (
        <ContextPanel
          title={displayLabel}
          items={contextItems}
          preview={isPreviewing}
          onSelect={onSelect}
          onHide={() => setCol2Open(false)}
          hint={
            isPreviewing
              ? "Preview · click workspace to select"
              : col1Expanded
                ? "Hover workspaces to preview modes"
                : "Hover column 1 to switch"
          }
        />
      ) : (
        <button
          type="button"
          className="sidebar-prototype-col2-reopen"
          onClick={() => setCol2Open(true)}
          title="Show modes panel"
        >
          Modes ›
        </button>
      )}
    </div>
  );
}
