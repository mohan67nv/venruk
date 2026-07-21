"use client";

import React, { useMemo } from "react";

import { useWorkspaceRepoOptional } from "@/lib/workspace-repo-context";

interface RepositorySelectorProps {
  currentRepo: string;
}

export default function RepositorySelector({ currentRepo }: RepositorySelectorProps) {
  const repoCtx = useWorkspaceRepoOptional();
  const options = useMemo(() => {
    const repos = repoCtx?.repos ?? [];
    if (repos.length === 0) {
      return [{ repo_id: currentRepo, display_name: currentRepo, project_root: "" }];
    }
    return repos;
  }, [currentRepo, repoCtx?.repos]);

  const selected = repoCtx?.activeRepoId ?? currentRepo;

  if (options.length <= 1) {
    return (
      <span className="workspace-topbar-meta-mono" title="Active repository">
        {selected}
      </span>
    );
  }

  return (
    <select
      className="workspace-repo-select"
      value={selected}
      aria-label="Select repository"
      disabled={repoCtx?.isLoading}
      onChange={(event) => {
        const match = options.find((repo) => repo.repo_id === event.target.value);
        if (match && repoCtx) {
          repoCtx.setActiveRepo(match);
        }
      }}
      style={{
        background: "var(--sidebar-select-bg, transparent)",
        color: "inherit",
        border: "1px solid var(--border-subtle, rgba(255,255,255,0.12))",
        borderRadius: "var(--radius-sm, 4px)",
        fontSize: "0.8125rem",
        padding: "0.15rem 0.35rem",
        maxWidth: "14rem",
      }}
    >
      {options.map((repo) => (
        <option key={repo.repo_id} value={repo.repo_id}>
          {repo.display_name || repo.repo_id}
        </option>
      ))}
    </select>
  );
}
