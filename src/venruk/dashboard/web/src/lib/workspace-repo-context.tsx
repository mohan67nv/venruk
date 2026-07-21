"use client";

import React, { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { useQueryClient } from "@tanstack/react-query";

export const REPO_ID_STORAGE_KEY = "venruk.face.repo_id";
export const PROJECT_ROOT_STORAGE_KEY = "venruk.face.project_root";

export interface WorkspaceRepoOption {
  repo_id: string;
  display_name: string;
  project_root: string;
  health_score?: number | null;
  last_scan_at?: string | null;
  source?: string;
}

type WorkspaceRepoContextValue = {
  activeRepoId: string;
  activeProjectRoot: string | null;
  repos: WorkspaceRepoOption[];
  isLoading: boolean;
  setActiveRepo: (repo: WorkspaceRepoOption) => void;
};

const WorkspaceRepoContext = createContext<WorkspaceRepoContextValue | null>(null);

function readStoredRepoId(): string | null {
  if (typeof window === "undefined") {
    return null;
  }
  return window.localStorage.getItem(REPO_ID_STORAGE_KEY);
}

function readStoredProjectRoot(): string | null {
  if (typeof window === "undefined") {
    return null;
  }
  return window.localStorage.getItem(PROJECT_ROOT_STORAGE_KEY);
}

export function workspaceScopeQuery(): string {
  if (typeof window === "undefined") {
    return "";
  }
  const params = new URLSearchParams();
  const repoId = readStoredRepoId();
  const projectRoot = readStoredProjectRoot();
  if (repoId) {
    params.set("repo_id", repoId);
  }
  if (projectRoot) {
    params.set("project_root", projectRoot);
  }
  return params.toString();
}

export function withWorkspaceScope(url: string): string {
  const scope = workspaceScopeQuery();
  if (!scope) {
    return url;
  }
  const joiner = url.includes("?") ? "&" : "?";
  return `${url}${joiner}${scope}`;
}

export function WorkspaceRepoProvider({
  children,
  initialRepoId,
}: {
  children: React.ReactNode;
  initialRepoId?: string;
}) {
  const queryClient = useQueryClient();
  const [repos, setRepos] = useState<WorkspaceRepoOption[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [activeRepoId, setActiveRepoId] = useState(
    () => readStoredRepoId() ?? initialRepoId ?? "venruk",
  );
  const [activeProjectRoot, setActiveProjectRoot] = useState<string | null>(() => readStoredProjectRoot());

  useEffect(() => {
    let cancelled = false;
    setIsLoading(true);
    void fetch(withWorkspaceScope("/api/workspace/repos"))
      .then(async (res) => {
        if (!res.ok) {
          throw new Error(`repos ${res.status}`);
        }
        return (await res.json()) as {
          repos?: WorkspaceRepoOption[];
          active_repo_id?: string;
        };
      })
      .then((data) => {
        if (cancelled) {
          return;
        }
        const nextRepos = data.repos ?? [];
        setRepos(nextRepos);
        const stored = readStoredRepoId();
        const preferred = stored ?? data.active_repo_id ?? initialRepoId;
        const match = preferred
          ? nextRepos.find((repo) => repo.repo_id === preferred) ?? nextRepos[0]
          : nextRepos[0];
        if (match) {
          setActiveRepoId(match.repo_id);
          setActiveProjectRoot(match.project_root);
          if (typeof window !== "undefined") {
            window.localStorage.setItem(REPO_ID_STORAGE_KEY, match.repo_id);
            window.localStorage.setItem(PROJECT_ROOT_STORAGE_KEY, match.project_root);
          }
        }
      })
      .catch(() => {
        if (!cancelled) {
          setRepos([]);
        }
      })
      .finally(() => {
        if (!cancelled) {
          setIsLoading(false);
        }
      });
    return () => {
      cancelled = true;
    };
  }, [initialRepoId]);

  const setActiveRepo = useCallback(
    (repo: WorkspaceRepoOption) => {
      setActiveRepoId(repo.repo_id);
      setActiveProjectRoot(repo.project_root);
      if (typeof window !== "undefined") {
        window.localStorage.setItem(REPO_ID_STORAGE_KEY, repo.repo_id);
        window.localStorage.setItem(PROJECT_ROOT_STORAGE_KEY, repo.project_root);
      }
      void queryClient.invalidateQueries({ queryKey: ["workspace"] });
    },
    [queryClient],
  );

  const value = useMemo(
    () => ({
      activeRepoId,
      activeProjectRoot,
      repos,
      isLoading,
      setActiveRepo,
    }),
    [activeProjectRoot, activeRepoId, isLoading, repos, setActiveRepo],
  );

  return <WorkspaceRepoContext.Provider value={value}>{children}</WorkspaceRepoContext.Provider>;
}

export function useWorkspaceRepo(): WorkspaceRepoContextValue {
  const ctx = useContext(WorkspaceRepoContext);
  if (!ctx) {
    throw new Error("useWorkspaceRepo must be used within WorkspaceRepoProvider");
  }
  return ctx;
}

export function useWorkspaceRepoOptional(): WorkspaceRepoContextValue | null {
  return useContext(WorkspaceRepoContext);
}
