"use client";

import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import dynamic from "next/dynamic";
import { useRouter, useSearchParams } from "next/navigation";
import { useQueryClient } from "@tanstack/react-query";

import DashboardShell from "@/components/DashboardShell";
import Header from "@/components/Header";
import Sidebar from "@/components/Sidebar";
import type { Density, ReportProfile } from "@/lib/types";
import {
  GOTO_MODE_ACTIONS,
  isMetaK,
  isTypingTarget,
  type CommandAction,
} from "@/lib/keyboard-shortcuts";
import {
  buildWorkspaceSearchParams,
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
import { WorkspaceModeRegistry } from "@/lib/workspace-mode-registry";
import { useWorkspaceSse } from "@/lib/hooks/useWorkspaceSse";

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

export default function WorkspaceShell() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const queryClient = useQueryClient();
  const scrollRef = useRef<HTMLDivElement>(null);
  const lastScrollTop = useRef(0);
  const gotoBuffer = useRef("");
  const gotoTimer = useRef<number | null>(null);
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [sidebarPinned, setSidebarPinned] = useState(true);
  const [paletteOpen, setPaletteOpen] = useState(false);
  const [helpOpen, setHelpOpen] = useState(false);
  const [scanConfirmOpen, setScanConfirmOpen] = useState(false);

  const invalidateWorkspaceViews = useCallback(() => {
    void queryClient.invalidateQueries({ queryKey: ["workspace", "view"] });
  }, [queryClient]);

  useWorkspaceSse(invalidateWorkspaceViews);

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
    (modeId: FaceModeId, nextProfile: ReportProfile, nextDensity: Density) => {
      router.replace(buildWorkspaceSearchParams(modeId, nextProfile, nextDensity), {
        scroll: false,
      });
    },
    [router],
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
      syncUrl(modeId, prefs.profile, prefs.density);
      scrollRef.current?.scrollTo({ top: 0, behavior: "smooth" });
    },
    [syncUrl],
  );

  const handleProfileChange = useCallback(
    (nextProfile: ReportProfile) => {
      setProfile(nextProfile);
      saveModePreferences(activeModeId, { profile: nextProfile, density });
      syncUrl(activeModeId, nextProfile, density);
    },
    [activeModeId, density, syncUrl],
  );

  const handleDensityChange = useCallback(
    (nextDensity: Density) => {
      setDensity(nextDensity);
      saveModePreferences(activeModeId, { profile, density: nextDensity });
      syncUrl(activeModeId, profile, nextDensity);
    },
    [activeModeId, profile, syncUrl],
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
      setSidebarCollapsed(true);
    } else if (!scrollingDown && top < SCROLL_HIDE_THRESHOLD) {
      setSidebarCollapsed(false);
    }
  }, [sidebarPinned]);

  const closeOverlays = useCallback(() => {
    setPaletteOpen(false);
    setHelpOpen(false);
    setScanConfirmOpen(false);
  }, []);

  const paletteActions = useMemo<CommandAction[]>(() => {
    const modeActions = GOTO_MODE_ACTIONS.map((item) => ({
      id: `mode-${item.modeId}`,
      label: item.label,
      hint: item.keys,
      keywords: item.modeId,
      run: () => handleModeChange(item.modeId),
    }));
    return [
      ...modeActions,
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
    ];
  }, [density, handleDensityChange, handleModeChange, handleProfileChange, profile]);

  useEffect(() => {
    const onKeyDown = (event: KeyboardEvent) => {
      if (isMetaK(event)) {
        event.preventDefault();
        setPaletteOpen((open) => !open);
        setHelpOpen(false);
        setScanConfirmOpen(false);
        return;
      }

      if (paletteOpen || helpOpen || scanConfirmOpen) {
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
    paletteOpen,
    profile,
    scanConfirmOpen,
  ]);

  const sidebarVisible = sidebarPinned || !sidebarCollapsed;
  const activeMode = getFaceMode(activeModeId) ?? DEFAULT_FACE_MODE;

  return (
    <div className="workspace-app">
      <aside
        className={`workspace-sidebar${!sidebarVisible ? " workspace-sidebar--collapsed" : ""}`}
        onMouseEnter={!sidebarPinned ? () => setSidebarCollapsed(false) : undefined}
      >
        <Sidebar
          modes={WorkspaceModeRegistry.getSidebarModes()}
          activeModeId={activeModeId}
          profile={profile}
          density={density}
          onModeChange={handleModeChange}
          onProfileChange={handleProfileChange}
          onDensityChange={handleDensityChange}
          onCycleProfile={() => handleProfileChange(cycleValue(PROFILES, profile))}
          onCycleDensity={() => handleDensityChange(cycleValue(DENSITIES, density))}
        />
      </aside>

      <div
        className={`workspace-main${!sidebarVisible ? " workspace-main--sidebar-collapsed" : ""}`}
      >
        <div className="workspace-header">
          <Header
            modeLabel={activeMode.label}
            profile={profile}
            density={density}
            onOpenCommandPalette={() => setPaletteOpen(true)}
          />
        </div>
        <div
          ref={scrollRef}
          className="workspace-scroll"
          onScroll={handleContentScroll}
        >
          <div className="container animate-fade-in">
            <WorkspaceDensityProvider density={density} setDensity={handleDensityChange}>
              <DashboardShell
                viewKind={activeMode.viewKind}
                profile={profile}
                density={density}
              />
            </WorkspaceDensityProvider>
          </div>
        </div>
      </div>

      <button
        type="button"
        className={`workspace-sidebar-toggle${sidebarVisible ? " workspace-sidebar-toggle--expanded" : ""}`}
        aria-label={sidebarVisible ? "Unpin sidebar (auto-hide on scroll)" : "Show sidebar"}
        title={sidebarPinned ? "Auto-hide sidebar on scroll" : "Pin sidebar open"}
        onClick={() => {
          if (sidebarPinned) {
            setSidebarPinned(false);
            setSidebarCollapsed(false);
          } else if (sidebarCollapsed) {
            setSidebarCollapsed(false);
            setSidebarPinned(true);
          } else {
            setSidebarPinned(true);
            setSidebarCollapsed(false);
          }
        }}
      >
        {sidebarVisible ? "◧" : "☰"}
      </button>

      <CommandPalette open={paletteOpen} actions={paletteActions} onClose={() => setPaletteOpen(false)} />
      <ShortcutHelpSheet open={helpOpen} onClose={() => setHelpOpen(false)} />
      <ScanConfirmDialog
        open={scanConfirmOpen}
        onClose={() => setScanConfirmOpen(false)}
        onConfirm={() => {
          void navigator.clipboard?.writeText("venruk scan .");
          setScanConfirmOpen(false);
        }}
      />
    </div>
  );
}
