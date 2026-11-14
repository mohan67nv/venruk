"use client";

import React, { useEffect, useState } from "react";

import { PlatformIcon } from "@/components/sidebar/SidebarIcons";
import {
  getSidebarContextItems,
  isSidebarContextItemActive,
  type SidebarContextItem,
} from "@/lib/sidebar-context-nav";
import type { GhostFeature, TierEntitlements } from "@/lib/entitlements";
import type { OrganizationSubview } from "@/lib/organization-workspace";
import type { FaceModeId, FaceModeRegistration } from "@/lib/workspace-modes";
import type { PlatformWorkspace, PlatformWorkspaceId } from "@/lib/workspace-platform-routes";

const COL1_COLLAPSED = 56;
const COL1_EXPANDED = 220;
const COL2_WIDTH = 232;
const COL2_REOPEN = 28;
const COL2_OPEN_KEY = "venruk.sidebar.col2Open";

interface SidebarProps {
  platformWorkspaces: readonly PlatformWorkspace[];
  activePlatformId: PlatformWorkspaceId;
  modes: readonly FaceModeRegistration[];
  activeModeId: FaceModeId;
  orgSubviews: readonly OrganizationSubview[];
  activeOrgSubview: OrganizationSubview;
  pathname: string;
  entitlements?: TierEntitlements;
  ghostFeatures?: readonly GhostFeature[];
  onPlatformChange: (platformId: PlatformWorkspaceId) => void;
  onContextItemSelect: (platformId: PlatformWorkspaceId, item: SidebarContextItem) => void;
  onOpenCommandPalette: () => void;
  onLayoutWidthChange: (widthPx: number) => void;
}

function SidebarLink({
  label,
  active,
  compact,
  icon,
  locked,
  ghostMessage,
  onClick,
  onMouseEnter,
}: {
  label: string;
  active?: boolean;
  compact?: boolean;
  icon?: React.ReactNode;
  locked?: boolean;
  ghostMessage?: string;
  onClick: () => void;
  onMouseEnter?: () => void;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      onMouseEnter={onMouseEnter}
      title={locked ? ghostMessage ?? `${label} — upgrade to unlock` : label}
      aria-current={active ? "page" : undefined}
      aria-disabled={locked ? true : undefined}
      className={`sidebar-mode-link workspace-sidebar-link${active ? " sidebar-mode-link--active" : ""}${
        compact ? " workspace-sidebar-link--compact" : ""
      }${locked ? " sidebar-mode-link--locked" : ""}`}
    >
      {icon ? <span className="sidebar-mode-icon" aria-hidden="true">{icon}</span> : null}
      <span className="sidebar-mode-label">
        {locked ? <span aria-hidden="true">🔒 </span> : null}
        {label}
      </span>
    </button>
  );
}

export default function Sidebar({
  platformWorkspaces,
  activePlatformId,
  modes,
  activeModeId,
  orgSubviews,
  activeOrgSubview,
  pathname,
  entitlements,
  ghostFeatures,
  onPlatformChange,
  onContextItemSelect,
  onOpenCommandPalette,
  onLayoutWidthChange,
}: SidebarProps) {
  const [col1Expanded, setCol1Expanded] = useState(false);
  const [hoverPlatformId, setHoverPlatformId] = useState<PlatformWorkspaceId | null>(null);
  const [col2Open, setCol2Open] = useState(true);

  useEffect(() => {
    if (typeof window === "undefined") {
      return;
    }
    const stored = window.localStorage.getItem(COL2_OPEN_KEY);
    if (stored === "0") {
      setCol2Open(false);
    }
  }, []);

  const previewPlatformId = col1Expanded && hoverPlatformId ? hoverPlatformId : activePlatformId;
  const isPreviewing =
    col1Expanded && hoverPlatformId !== null && hoverPlatformId !== activePlatformId;

  const previewWorkspace =
    platformWorkspaces.find((workspace) => workspace.id === previewPlatformId) ??
    platformWorkspaces[0];
  const contextItems = getSidebarContextItems(previewPlatformId, {
    modes,
    orgSubviews,
    entitlements,
    ghostFeatures,
  });

  const layoutWidth = col2Open
    ? (col1Expanded ? COL1_EXPANDED : COL1_COLLAPSED) + COL2_WIDTH
    : COL1_COLLAPSED + COL2_REOPEN;

  useEffect(() => {
    onLayoutWidthChange(layoutWidth);
  }, [layoutWidth, onLayoutWidthChange]);

  const pickPlatform = (platformId: PlatformWorkspaceId) => {
    setHoverPlatformId(null);
    setCol1Expanded(false);
    setCol2Open(true);
    if (typeof window !== "undefined") {
      window.localStorage.setItem(COL2_OPEN_KEY, "1");
    }
    onPlatformChange(platformId);
  };

  const collapseCol1 = () => {
    setCol1Expanded(false);
    setHoverPlatformId(null);
  };

  const hideCol2 = () => {
    setCol2Open(false);
    if (typeof window !== "undefined") {
      window.localStorage.setItem(COL2_OPEN_KEY, "0");
    }
  };

  const showCol2 = () => {
    setCol2Open(true);
    if (typeof window !== "undefined") {
      window.localStorage.setItem(COL2_OPEN_KEY, "1");
    }
  };

  return (
    <div
      className={`workspace-sidebar-two-col${
        col1Expanded ? " workspace-sidebar-two-col--col1-open" : ""
      }${col2Open ? "" : " workspace-sidebar-two-col--col2-closed"}${
        isPreviewing ? " workspace-sidebar-two-col--preview" : ""
      }`}
    >
      <div
        className="workspace-sidebar-rail-zone"
        onMouseEnter={() => setCol1Expanded(true)}
        onMouseLeave={collapseCol1}
      >
        <div
          className={`workspace-sidebar-col1${
            col1Expanded ? " workspace-sidebar-col1--expanded" : " workspace-sidebar-col1--collapsed"
          }`}
        >
          {col1Expanded ? (
            <>
              <p className="widget-label workspace-sidebar-section-label">Workspaces</p>
              <nav className="workspace-sidebar-nav" aria-label="Workspaces">
                {platformWorkspaces.map((workspace) => (
                  <SidebarLink
                    key={workspace.id}
                    label={workspace.label}
                    icon={<PlatformIcon platformId={workspace.id} />}
                    active={(hoverPlatformId ?? activePlatformId) === workspace.id}
                    onMouseEnter={() => setHoverPlatformId(workspace.id)}
                    onClick={() => pickPlatform(workspace.id)}
                  />
                ))}
              </nav>
            </>
          ) : (
            <>
              <div className="workspace-sidebar-brand-mark" aria-hidden="true">
                V
              </div>
              <nav className="workspace-sidebar-nav" aria-label="Workspace icons">
                {platformWorkspaces.map((workspace) => (
                  <SidebarLink
                    key={workspace.id}
                    label={workspace.label}
                    icon={<PlatformIcon platformId={workspace.id} />}
                    compact
                    active={activePlatformId === workspace.id}
                    onClick={() => pickPlatform(workspace.id)}
                  />
                ))}
              </nav>
            </>
          )}
        </div>
      </div>

      {col2Open ? (
        <aside className="workspace-sidebar-col2" aria-label={`${previewWorkspace.label} navigation`}>
          <div className="workspace-sidebar-col2-head">
            <div>
              <strong>{previewWorkspace.label}</strong>
              <span>
                {isPreviewing
                  ? "Preview · click workspace to select"
                  : col1Expanded
                    ? "Hover workspaces to preview modes"
                    : "Hover column 1 to switch"}
              </span>
            </div>
            <button type="button" className="workspace-sidebar-col2-hide" onClick={hideCol2}>
              Hide
            </button>
          </div>
          <nav className="workspace-sidebar-nav">
            {contextItems.map((item) => (
              <SidebarLink
                key={item.id}
                label={item.label}
                locked={item.locked}
                ghostMessage={item.ghostMessage}
                active={isSidebarContextItemActive(previewPlatformId, item, {
                  activeModeId,
                  activeOrgSubview,
                  pathname,
                })}
                onClick={() => onContextItemSelect(previewPlatformId, item)}
              />
            ))}
          </nav>
          <div className="workspace-sidebar-col2-footer">
            <button type="button" className="workspace-sidebar-footer-btn" onClick={onOpenCommandPalette}>
              ⌘K
            </button>
          </div>
        </aside>
      ) : (
        <button type="button" className="workspace-sidebar-col2-reopen" onClick={showCol2}>
          Modes ›
        </button>
      )}
    </div>
  );
}
