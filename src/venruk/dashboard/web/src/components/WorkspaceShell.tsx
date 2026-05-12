"use client";

import React, { useCallback, useEffect, useMemo, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";

import DashboardShell from "@/components/DashboardShell";
import Header from "@/components/Header";
import Sidebar from "@/components/Sidebar";
import type { Density, ReportProfile } from "@/lib/types";
import {
  buildWorkspaceSearchParams,
  loadModePreferences,
  saveModePreferences,
} from "@/lib/workspace-prefs";
import {
  DEFAULT_FACE_MODE,
  FACE_MODES,
  getFaceMode,
  isFaceModeId,
  type FaceModeId,
} from "@/lib/workspace-modes";

const PROFILES: ReportProfile[] = ["developer", "lead", "executive", "compliance"];
const DENSITIES: Density[] = ["summary", "standard", "forensic"];

function cycleValue<T extends string>(values: readonly T[], current: T): T {
  const index = values.indexOf(current);
  return values[(index + 1) % values.length];
}

export default function WorkspaceShell() {
  const router = useRouter();
  const searchParams = useSearchParams();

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

  const handleModeChange = (modeId: FaceModeId) => {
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
  };

  const handleProfileChange = (nextProfile: ReportProfile) => {
    setProfile(nextProfile);
    saveModePreferences(activeModeId, { profile: nextProfile, density });
    syncUrl(activeModeId, nextProfile, density);
  };

  const handleDensityChange = (nextDensity: Density) => {
    setDensity(nextDensity);
    saveModePreferences(activeModeId, { profile, density: nextDensity });
    syncUrl(activeModeId, profile, nextDensity);
  };

  const activeMode = getFaceMode(activeModeId) ?? DEFAULT_FACE_MODE;

  return (
    <>
      <Sidebar
        modes={FACE_MODES}
        activeModeId={activeModeId}
        profile={profile}
        density={density}
        onModeChange={handleModeChange}
        onProfileChange={handleProfileChange}
        onDensityChange={handleDensityChange}
        onCycleProfile={() => handleProfileChange(cycleValue(PROFILES, profile))}
        onCycleDensity={() => handleDensityChange(cycleValue(DENSITIES, density))}
      />
      <main style={{ flex: 1, display: "flex", flexDirection: "column", overflow: "hidden" }}>
        <Header
          modeLabel={activeMode.label}
          profile={profile}
          density={density}
        />
        <div style={{ flex: 1, overflowY: "auto", padding: "2rem" }}>
          <div className="container animate-fade-in">
            <DashboardShell
              viewKind={activeMode.viewKind}
              profile={profile}
              density={density}
            />
          </div>
        </div>
      </main>
    </>
  );
}
