"use client";

import React, { useCallback, useEffect, useState } from "react";

import { fetchExperienceSearch, type ExperienceSearchHit } from "@/lib/v1-api";

interface GlobalSearchBarProps {
  onNavigateHit: (hit: ExperienceSearchHit) => void;
  onOpenPalette: () => void;
}

export default function GlobalSearchBar({ onNavigateHit, onOpenPalette }: GlobalSearchBarProps) {
  const [query, setQuery] = useState("");
  const [hits, setHits] = useState<ExperienceSearchHit[]>([]);
  const [open, setOpen] = useState(false);

  useEffect(() => {
    const needle = query.trim();
    if (needle.length < 2) {
      setHits([]);
      return undefined;
    }
    let cancelled = false;
    const timer = window.setTimeout(() => {
      fetchExperienceSearch(needle, 8)
        .then((response) => {
          if (!cancelled) {
            setHits(response.results ?? []);
            setOpen(true);
          }
        })
        .catch(() => {
          if (!cancelled) {
            setHits([]);
          }
        });
    }, 200);
    return () => {
      cancelled = true;
      window.clearTimeout(timer);
    };
  }, [query]);

  const selectHit = useCallback(
    (hit: ExperienceSearchHit) => {
      setOpen(false);
      setQuery("");
      onNavigateHit(hit);
    },
    [onNavigateHit],
  );

  return (
    <div className="workspace-global-search" style={{ position: "relative", minWidth: "12rem" }}>
      <input
        type="search"
        className="vds-input"
        placeholder="Search repos, commands…"
        aria-label="Global search"
        value={query}
        onChange={(event) => setQuery(event.target.value)}
        onFocus={() => setOpen(hits.length > 0)}
        onKeyDown={(event) => {
          if (event.key === "Escape") {
            setOpen(false);
            setQuery("");
          }
          if (event.key === "Enter" && event.metaKey) {
            event.preventDefault();
            onOpenPalette();
          }
        }}
        style={{ width: "100%", fontSize: "0.8rem" }}
      />
      {open && hits.length > 0 ? (
        <ul
          className="workspace-global-search-results glass-panel"
          role="listbox"
          style={{
            position: "absolute",
            top: "calc(100% + 0.35rem)",
            right: 0,
            left: 0,
            zIndex: 60,
            margin: 0,
            padding: "0.35rem",
            listStyle: "none",
            maxHeight: "240px",
            overflowY: "auto",
          }}
        >
          {hits.map((hit) => (
            <li key={hit.item_id}>
              <button
                type="button"
                role="option"
                className="workspace-global-search-hit"
                style={{
                  width: "100%",
                  textAlign: "left",
                  padding: "0.45rem 0.55rem",
                  border: "none",
                  background: "transparent",
                  color: "inherit",
                  cursor: "pointer",
                  borderRadius: "6px",
                }}
                onClick={() => selectHit(hit)}
              >
                <span className="text-sm">{hit.title}</span>
                {hit.category ? (
                  <span className="text-xs text-muted" style={{ display: "block" }}>
                    {hit.category}
                  </span>
                ) : null}
              </button>
            </li>
          ))}
        </ul>
      ) : null}
    </div>
  );
}
