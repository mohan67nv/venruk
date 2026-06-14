"use client";

import React, { createContext, useContext } from "react";

import type { Density } from "@/lib/types";

interface WorkspaceDensityContextValue {
  density: Density;
  setDensity: (density: Density) => void;
}

const WorkspaceDensityContext = createContext<WorkspaceDensityContextValue | null>(null);

export function WorkspaceDensityProvider({
  density,
  setDensity,
  children,
}: WorkspaceDensityContextValue & { children: React.ReactNode }) {
  return (
    <WorkspaceDensityContext.Provider value={{ density, setDensity }}>
      {children}
    </WorkspaceDensityContext.Provider>
  );
}

export function useWorkspaceDensity(): WorkspaceDensityContextValue {
  const ctx = useContext(WorkspaceDensityContext);
  if (!ctx) {
    throw new Error("useWorkspaceDensity must be used within WorkspaceDensityProvider");
  }
  return ctx;
}

export function useWorkspaceDensityOptional(): WorkspaceDensityContextValue | null {
  return useContext(WorkspaceDensityContext);
}
