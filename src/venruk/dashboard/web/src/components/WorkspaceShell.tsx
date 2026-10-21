"use client";

import React, { Suspense, useCallback, useEffect, useMemo, useRef, useState } from "react";
import dynamic from "next/dynamic";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { useQueryClient } from "@tanstack/react-query";

import Header from "@/components/Header";
import Sidebar from "@/components/Sidebar";
import EngineeringSubNav from "@/components/EngineeringSubNav";
import PrReviewPanel from "@/components/PrReviewPanel";
import HomeWorkspacePanel from "@/components/platform/HomeWorkspacePanel";
import OrganizationSubNav from "@/components/organization/OrganizationSubNav";
import KnowledgeWorkspacePanel from "@/components/knowledge/KnowledgeWorkspacePanel";
import OrganizationWorkspacePanel from "@/components/organization/OrganizationWorkspacePanel";
import PlatformWorkspacePanel from "@/components/platform/PlatformWorkspacePanel";
import { organizationSubviewFromPathname, organizationSubviewPath } from "@/lib/organization-workspace";
import { filterPlatformWorkspaces } from "@/lib/customer-segment";
import { useCustomerSegment } from "@/lib/hooks/useCustomerSegment";
import ExecutionWorkspacePanel from "@/components/execution/ExecutionWorkspacePanel";
import type { Density, ReportProfile } from "@/lib/types";
import {
  GOTO_MODE_ACTIONS,
  isMetaK,
  isTypingTarget,
  type CommandAction,
} from "@/lib/keyboard-shortcuts";
import {
  loadModePreferences,
  saveModePreferences,
} from "@/lib/workspace-prefs";
import { WorkspaceDensityProvider } from "@/lib/workspace-density-context";
import {
  DEFAULT_FACE_MODE,
  getFaceMode,
  isFaceModeId,
  type FaceModeId,
} from "@/lib/workspace-modes";
import {
  buildWorkspaceUrl,
  getPlatformWorkspace,
  listPlatformWorkspaces,
  platformFromPathname,
  type PlatformWorkspaceId,
} from "@/lib/workspace-platform-routes";
import { useWorkspaceAuth } from "@/lib/workspace-auth";
import { useScanEvents } from "@/lib/hooks/useScanEvents";
import { WorkspaceModeRegistry } from "@/lib/workspace-mode-registry";
import { downloadWorkspaceExport } from "@/lib/workspace-exports";
import { useWorkspaceSse } from "@/lib/hooks/useWorkspaceSse";
import { useWorkspaceTopbar } from "@/lib/hooks/useWorkspaceTopbar";
import type { ExperienceSearchHit } from "@/lib/v1-api";
import { useToast } from "@/vds/primitives/Toast";
import DashboardShell from "@/components/DashboardShell";

const CommandPalette = dynamic(() => import("@/components/CommandPalette"), { ssr: false });
const ShortcutHelpSheet = dynamic(() => import("@/components/ShortcutHelpSheet"), { ssr: false });
const ScanConfirmDialog = dynamic(() => import("@/components/ScanConfirmDialog"), { ssr: false });

const PROFILES: ReportProfile[] = ["developer", "lead", "executive", "compliance"];
const DENSITIES: Density[] = ["summary", "standard", "forensic"];
const SCROLL_HIDE_THRESHOLD = 64;
const GOTO_WINDOW_MS = 900;

function cycleValue<T extends string>(values: readonly T[], current: T): T {
  const index = values.indexOf(current);
  return values[(index + 1) % values.length];
}

function WorkspaceShellInner() {
  const router = useRouter();
  const pathname = usePathname();
  const searchParams = useSearchParams();
  const queryClient = useQueryClient();
  const auth = useWorkspaceAuth();
  const { pushToast } = useToast();
  const scanProgress = useScanEvents();
  const { policy: segmentPolicy } = useCustomerSegment();
  const platformId = platformFromPathname(pathname);
  const platform = getPlatformWorkspace(platformId);
  const orgSubview = organizationSubviewFromPathname(pathname);
  const visiblePlatformWorkspaces = useMemo(
    () => filterPlatformWorkspaces(listPlatformWorkspaces(), segmentPolicy),
    [segmentPolicy],
  );
  const scrollRef = useRef<HTMLDivElement>(null);
  const lastScrollTop = useRef(0);
  const gotoBuffer = useRef("");
  const gotoTimer = useRef<number | null>(null);
  const [sidebarCompact, setSidebarCompact] = useState(false);
  const [sidebarPinned, setSidebarPinned] = useState(true);
  const [paletteOpen, setPaletteOpen] = useState(false);
  const [helpOpen, setHelpOpen] = useState(false);
  const [scanConfirmOpen, setScanConfirmOpen] = useState(false);
  const [notificationsOpen, setNotificationsOpen] = useState(false);
  const [prReviewOpen, setPrReviewOpen] = useState(false);

  const invalidateWorkspaceViews = useCallback(() => {
    void queryClient.invalidateQueries({ queryKey: ["workspace", "view"] });
    void queryClient.invalidateQueries({ queryKey: ["workspace", "meta"] });
    void queryClient.invalidateQueries({ queryKey: ["workspace", "notifications"] });
    pushToast({
      title: "Workspace updated",
      description: "New engineering data is available.",
      tone: "success",
    });
  }, [pushToast, queryClient]);

  useWorkspaceSse(invalidateWorkspaceViews);

  useEffect(() => {
    if (platformId === "organization" && !segmentPolicy.showOrganizationInSidebar) {
      router.replace(segmentPolicy.defaultLanding);
      return;
    }
    if (
      platformId === "organization" &&
      segmentPolicy.organizationSubviews.length > 0 &&
      !segmentPolicy.organizationSubviews.includes(orgSubview)
    ) {
      router.replace(organizationSubviewPath(segmentPolicy.organizationSubviews[0]));
    }
  }, [orgSubview, platformId, router, segmentPolicy]);

  useEffect(() => {
    if (scanProgress.status === "completed") {
      invalidateWorkspaceViews();
      pushToast({
        title: "Scan complete",
        description: scanProgress.repoId ? `${scanProgress.repoId} updated.` : "Workspace data refreshed.",
        tone: "success",
      });
    } else if (scanProgress.status === "failed") {
      pushToast({
        title: "Scan failed",
        description: scanProgress.errorMessage ?? "Check scan logs and retry.",
        tone: "danger",
      });
    }
  }, [
    invalidateWorkspaceViews,
    pushToast,
    scanProgress.errorMessage,
    scanProgress.repoId,
    scanProgress.status,
  ]);

  const initialMode = useMemo(() => {
    const fromUrl = searchParams.get("mode");
    if (fromUrl && isFaceModeId(fromUrl)) {
      return getFaceMode(fromUrl) ?? DEFAULT_FACE_MODE;
    }
    return DEFAULT_FACE_MODE;
  }, [searchParams]);

  const [activeModeId, setActiveModeId] = useState<FaceModeId>(initialMode.modeId);
  const [profile, setProfile] = useState<ReportProfile>(initialMode.defaultProfile);
  const [density, setDensity] = useState<Density>(initialMode.defaultDensity);
  const topbar = useWorkspaceTopbar(density);

  useEffect(() => {
    const mode = getFaceMode(activeModeId) ?? DEFAULT_FACE_MODE;
    const urlProfile = searchParams.get("profile") as ReportProfile | null;
    const urlDensity = searchParams.get("density") as Density | null;
    const stored = loadModePreferences(activeModeId, {
      profile: mode.defaultProfile,
      density: mode.defaultDensity,
    });
    setProfile(urlProfile && PROFILES.includes(urlProfile) ? urlProfile : stored.profile);
    setDensity(urlDensity && DENSITIES.includes(urlDensity) ? urlDensity : stored.density);
  }, [activeModeId, searchParams]);

  const syncUrl = useCallback(
    (nextPlatform: PlatformWorkspaceId, modeId: FaceModeId, nextProfile: ReportProfile, nextDensity: Density) => {
      router.replace(
        buildWorkspaceUrl({
          platform: nextPlatform,
          modeId,
          profile: nextProfile,
          density: nextDensity,
        }),
        { scroll: false },
      );
    },
    [router],
  );

  const handlePlatformChange = useCallback(
    (nextPlatform: PlatformWorkspaceId) => {
      syncUrl(nextPlatform, activeModeId, profile, density);
      scrollRef.current?.scrollTo({ top: 0, behavior: "smooth" });
    },
    [activeModeId, density, profile, syncUrl],
  );

  const handleModeChange = useCallback(
    (modeId: FaceModeId) => {
      const mode = getFaceMode(modeId) ?? DEFAULT_FACE_MODE;
      const prefs = loadModePreferences(modeId, {
        profile: mode.defaultProfile,
        density: mode.defaultDensity,
      });
      setActiveModeId(modeId);
      setProfile(prefs.profile);
      setDensity(prefs.density);
      saveModePreferences(modeId, prefs);
      const targetPlatform: PlatformWorkspaceId =
        platformId === "home" || platformId === "engineering" ? platformId : "engineering";
      syncUrl(targetPlatform, modeId, prefs.profile, prefs.density);
      scrollRef.current?.scrollTo({ top: 0, behavior: "smooth" });
    },
    [platformId, syncUrl],
  );

  const handleProfileChange = useCallback(
    (nextProfile: ReportProfile) => {
      setProfile(nextProfile);
      saveModePreferences(activeModeId, { profile: nextProfile, density });
      syncUrl(platformId, activeModeId, nextProfile, density);
    },
    [activeModeId, density, platformId, syncUrl],
  );

  const handleDensityChange = useCallback(
    (nextDensity: Density) => {
      setDensity(nextDensity);
      saveModePreferences(activeModeId, { profile, density: nextDensity });
      syncUrl(platformId, activeModeId, profile, nextDensity);
    },
    [activeModeId, platformId, profile, syncUrl],
  );

  const handleSearchHit = useCallback(
    (hit: ExperienceSearchHit) => {
      const metadata = hit.metadata ?? {};
      const modeFromMeta = typeof metadata.mode === "string" ? metadata.mode : null;
      if (modeFromMeta && isFaceModeId(modeFromMeta)) {
        handleModeChange(modeFromMeta);
        return;
      }
      if (hit.category === "mode" && isFaceModeId(hit.item_id)) {
        handleModeChange(hit.item_id);
        return;
      }
      handlePlatformChange("engineering");
    },
    [handleModeChange, handlePlatformChange],
  );

  const handleContentScroll = useCallback(() => {
    if (sidebarPinned) {
      return;
    }
    const node = scrollRef.current;
    if (!node) {
      return;
    }
    const top = node.scrollTop;
    const scrollingDown = top > lastScrollTop.current;
    lastScrollTop.current = top;

    if (scrollingDown && top > SCROLL_HIDE_THRESHOLD) {
      setSidebarCompact(true);
    } else if (!scrollingDown && top < SCROLL_HIDE_THRESHOLD) {
      setSidebarCompact(false);
    }
  }, [sidebarPinned]);

  const closeOverlays = useCallback(() => {
    setPaletteOpen(false);
    setHelpOpen(false);
    setScanConfirmOpen(false);
    setNotificationsOpen(false);
    setPrReviewOpen(false);
  }, []);

  const paletteActions = useMemo<CommandAction[]>(() => {
    const modeActions = GOTO_MODE_ACTIONS.map((item) => ({
      id: `mode-${item.modeId}`,
      label: item.label,
      hint: item.keys,
      keywords: item.modeId,
      run: () => handleModeChange(item.modeId),
    }));
    const platformActions: CommandAction[] = visiblePlatformWorkspaces
      .filter((workspace) => workspace.id !== platformId)
      .map((workspace) => ({
        id: `platform-${workspace.id}`,
        label: `Go to ${workspace.label}`,
        hint: workspace.path,
        keywords: `${workspace.id} ${workspace.label}`,
        run: () => handlePlatformChange(workspace.id),
      }));
    return [
      ...platformActions,
      ...modeActions,
      {
        id: "go-home",
        label: "Go to Home",
        hint: "/",
        run: () => handlePlatformChange("home"),
      },
      {
        id: "export-url",
        label: "Copy workspace link",
        hint: "export",
        keywords: "export share deep link",
        run: () => {
          const url = new URL(
            buildWorkspaceUrl({
              platform: platformId,
              modeId: activeModeId,
              profile,
              density,
            }),
            window.location.origin,
          );
          void navigator.clipboard?.writeText(url.toString());
          pushToast({ title: "Link copied", description: "Workspace deep link copied to clipboard." });
        },
      },
      {
        id: "cycle-density",
        label: "Cycle density",
        hint: "d",
        run: () => handleDensityChange(cycleValue(DENSITIES, density)),
      },
      {
        id: "cycle-profile",
        label: "Cycle profile",
        hint: "p",
        run: () => handleProfileChange(cycleValue(PROFILES, profile)),
      },
      {
        id: "scan",
        label: "Run scan",
        hint: "s",
        run: () => setScanConfirmOpen(true),
      },
      {
        id: "shortcuts",
        label: "Keyboard shortcuts",
        hint: "?",
        run: () => setHelpOpen(true),
      },
      {
        id: "notifications",
        label: "Open notifications",
        hint: "n",
        keywords: "notifications feed alerts",
        run: () => setNotificationsOpen(true),
      },
      {
        id: "pr-review",
        label: "Open PR review",
        hint: "pr",
        keywords: "pull request copilot review",
        run: () => setPrReviewOpen(true),
      },
      {
        id: "export-pdf",
        label: "Export PDF report",
        hint: "export pdf",
        keywords: "export download report",
        run: () => {
          void downloadWorkspaceExport("pdf", profile).then(() => {
            pushToast({ title: "Export started", description: "PDF report downloaded." });
          }).catch(() => {
            pushToast({ title: "Export failed", description: "Could not export PDF.", tone: "danger" });
          });
        },
      },
      {
        id: "export-html",
        label: "Export HTML report",
        hint: "export html",
        keywords: "export download html",
        run: () => {
          void downloadWorkspaceExport("html", profile).then(() => {
            pushToast({ title: "Export started", description: "HTML report downloaded." });
          }).catch(() => {
            pushToast({ title: "Export failed", description: "Could not export HTML.", tone: "danger" });
          });
        },
      },
      {
        id: "export-sarif",
        label: "Export SARIF",
        hint: "export sarif",
        keywords: "export sarif findings",
        run: () => {
          void downloadWorkspaceExport("sarif", profile).then(() => {
            pushToast({ title: "Export started", description: "SARIF file downloaded." });
          }).catch(() => {
            pushToast({ title: "Export failed", description: "Could not export SARIF.", tone: "danger" });
          });
        },
      },
    ];
  }, [
    activeModeId,
    density,
    handleDensityChange,
    handleModeChange,
    handlePlatformChange,
    handleProfileChange,
    platformId,
    profile,
    pushToast,
    visiblePlatformWorkspaces,
  ]);

  useEffect(() => {
    const onKeyDown = (event: KeyboardEvent) => {
      if (isMetaK(event)) {
        event.preventDefault();
        setPaletteOpen((open) => !open);
        setHelpOpen(false);
        setScanConfirmOpen(false);
        return;
      }

      if (paletteOpen || helpOpen || scanConfirmOpen || notificationsOpen || prReviewOpen) {
        if (event.key === "Escape") {
          event.preventDefault();
          closeOverlays();
        }
        return;
      }

      if (isTypingTarget(event.target)) {
        return;
      }

      if (event.key === "?") {
        event.preventDefault();
        setHelpOpen(true);
        return;
      }

      if (event.key === "d" || event.key === "D") {
        event.preventDefault();
        handleDensityChange(cycleValue(DENSITIES, density));
        return;
      }

      if (event.key === "p" || event.key === "P") {
        event.preventDefault();
        handleProfileChange(cycleValue(PROFILES, profile));
        return;
      }

      if (event.key === "s" || event.key === "S") {
        event.preventDefault();
        setScanConfirmOpen(true);
        return;
      }

      if (event.key === "n" || event.key === "N") {
        event.preventDefault();
        setNotificationsOpen(true);
        return;
      }

      if (event.key === "g" || event.key === "G") {
        event.preventDefault();
        gotoBuffer.current = "g";
        if (gotoTimer.current) {
          window.clearTimeout(gotoTimer.current);
        }
        gotoTimer.current = window.setTimeout(() => {
          gotoBuffer.current = "";
        }, GOTO_WINDOW_MS);
        return;
      }

      if (gotoBuffer.current === "g") {
        const match = GOTO_MODE_ACTIONS.find((item) => item.keys === `g ${event.key.toLowerCase()}`);
        gotoBuffer.current = "";
        if (gotoTimer.current) {
          window.clearTimeout(gotoTimer.current);
          gotoTimer.current = null;
        }
        if (match) {
          event.preventDefault();
          handleModeChange(match.modeId);
        }
      }
    };

    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [
    closeOverlays,
    density,
    handleDensityChange,
    handleModeChange,
    handleProfileChange,
    helpOpen,
    notificationsOpen,
    prReviewOpen,
    paletteOpen,
    profile,
    scanConfirmOpen,
  ]);

  const activeMode = getFaceMode(activeModeId) ?? DEFAULT_FACE_MODE;
  const headerLabel = platformId === "engineering" || platformId === "home" ? activeMode.label : platform.label;

  const workspaceContent = (() => {
    const showEngineeringNav = platformId === "engineering" || platformId === "home";
    const showOrganizationNav = platformId === "organization";
    const inner = (() => {
      if (platformId === "home") {
        return <HomeWorkspacePanel profile={profile} density={density} />;
      }
      if (platformId === "engineering") {
        return <DashboardShell viewKind={activeMode.viewKind} profile={profile} density={density} />;
      }
      if (platformId === "execution") {
        return <ExecutionWorkspacePanel />;
      }
      if (platformId === "organization") {
        return (
          <OrganizationWorkspacePanel
            profile={profile}
            density={density}
            subview={orgSubview}
          />
        );
      }
      if (platformId === "knowledge") {
        return <KnowledgeWorkspacePanel />;
      }
      return <PlatformWorkspacePanel platformId={platformId} />;
    })();
    return (
      <>
        {showEngineeringNav ? (
          <EngineeringSubNav
            activeModeId={activeModeId}
            prReviewOpen={prReviewOpen}
            onModeChange={handleModeChange}
            onOpenPrReview={() => setPrReviewOpen(true)}
          />
        ) : null}
        {showOrganizationNav ? (
          <OrganizationSubNav
            activeSubview={orgSubview}
            visibleSubviews={segmentPolicy.organizationSubviews}
          />
        ) : null}
        {inner}
      </>
    );
  })();

  const sidebarWidth = sidebarCompact ? "72px" : "260px";

  return (
    <div
      className="workspace-app"
      style={{ "--sidebar-width": sidebarWidth } as React.CSSProperties}
    >
      <aside
        className={`workspace-sidebar${sidebarCompact ? " workspace-sidebar--compact" : ""}`}
        onMouseEnter={!sidebarPinned && sidebarCompact ? () => setSidebarCompact(false) : undefined}
      >
        <Sidebar
          platformWorkspaces={visiblePlatformWorkspaces}
          activePlatformId={platformId}
          modes={WorkspaceModeRegistry.getSidebarModes()}
          activeModeId={activeModeId}
          profile={profile}
          density={density}
          showFaceModes={platform.showsFaceModes}
          onPlatformChange={handlePlatformChange}
          onModeChange={handleModeChange}
          onProfileChange={handleProfileChange}
          onDensityChange={handleDensityChange}
          onCycleProfile={() => handleProfileChange(cycleValue(PROFILES, profile))}
          onCycleDensity={() => handleDensityChange(cycleValue(DENSITIES, density))}
          onLogout={() => {
            auth.logout();
            router.push("/login");
          }}
        />
      </aside>

      <div className="workspace-main">
        <div className="workspace-header">
          <Header
            platformId={platformId}
            modeLabel={headerLabel}
            profile={profile}
            density={density}
            onOpenCommandPalette={() => setPaletteOpen(true)}
            onSearchHit={handleSearchHit}
            notificationsOpen={notificationsOpen}
            onToggleNotifications={() => setNotificationsOpen((open) => !open)}
            scanProgress={scanProgress}
          />
        </div>
        <div
          ref={scrollRef}
          className="workspace-scroll"
          onScroll={handleContentScroll}
        >
          <div className="container animate-fade-in">
            <WorkspaceDensityProvider density={density} setDensity={handleDensityChange}>
              {workspaceContent}
            </WorkspaceDensityProvider>
          </div>
        </div>
      </div>

      <button
        type="button"
        className={`workspace-sidebar-toggle${!sidebarCompact ? " workspace-sidebar-toggle--expanded" : ""}`}
        aria-label={sidebarCompact ? "Expand sidebar" : "Collapse sidebar to icons"}
        title={sidebarPinned ? "Collapse sidebar (auto-compact on scroll when unpinned)" : "Pin sidebar expanded"}
        onClick={() => {
          if (sidebarCompact) {
            setSidebarCompact(false);
            setSidebarPinned(true);
            return;
          }
          setSidebarCompact(true);
          setSidebarPinned(false);
        }}
      >
        {sidebarCompact ? "☰" : "◧"}
      </button>

      <CommandPalette
        open={paletteOpen}
        actions={paletteActions}
        onClose={() => setPaletteOpen(false)}
        onSearchHit={handleSearchHit}
      />
      <ShortcutHelpSheet open={helpOpen} onClose={() => setHelpOpen(false)} />
      <ScanConfirmDialog
        open={scanConfirmOpen}
        onClose={() => setScanConfirmOpen(false)}
        onConfirm={() => {
          void fetch("/api/workspace/scan", { method: "POST", headers: { "Content-Type": "application/json" } })
            .then(() => {
              pushToast({ title: "Scan started", description: "Workspace scan enqueued.", tone: "success" });
            })
            .catch(() => {
              pushToast({ title: "Scan failed", description: "Could not enqueue scan.", tone: "danger" });
            });
          setScanConfirmOpen(false);
        }}
      />
      <PrReviewPanel
        open={prReviewOpen}
        onClose={() => setPrReviewOpen(false)}
        activePrLabel={topbar.activePrLabel}
      />
    </div>
  );
}

export default function WorkspaceShell() {
  return (
    <Suspense fallback={<div className="text-muted" style={{ padding: "2rem" }}>Loading workspace…</div>}>
      <WorkspaceShellInner />
    </Suspense>
  );
}
