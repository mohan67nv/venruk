"use client";

import React, { memo, useEffect, useMemo, useRef, useState } from "react";

import type { CommandAction } from "@/lib/keyboard-shortcuts";
import { fetchExperienceSearch, type ExperienceSearchHit } from "@/lib/v1-api";

interface CommandPaletteProps {
  open: boolean;
  actions: CommandAction[];
  onClose: () => void;
  onSearchHit?: (hit: ExperienceSearchHit) => void;
}

type PaletteEntry =
  | { kind: "action"; action: CommandAction }
  | { kind: "search"; hit: ExperienceSearchHit };

function CommandPalette({ open, actions, onClose, onSearchHit }: CommandPaletteProps) {
  const [query, setQuery] = useState("");
  const [activeIndex, setActiveIndex] = useState(0);
  const [searchHits, setSearchHits] = useState<ExperienceSearchHit[]>([]);
  const inputRef = useRef<HTMLInputElement>(null);

  const filteredActions = useMemo(() => {
    const needle = query.trim().toLowerCase();
    if (!needle) {
      return actions;
    }
    return actions.filter((action) => {
      const haystack = `${action.label} ${action.hint ?? ""} ${action.keywords ?? ""}`.toLowerCase();
      return haystack.includes(needle);
    });
  }, [actions, query]);

  const entries = useMemo((): PaletteEntry[] => {
    const actionEntries: PaletteEntry[] = filteredActions.map((action) => ({
      kind: "action",
      action,
    }));
    if (query.trim().length >= 2 && searchHits.length > 0) {
      const searchEntries: PaletteEntry[] = searchHits.map((hit) => ({ kind: "search", hit }));
      return [...searchEntries, ...actionEntries];
    }
    return actionEntries;
  }, [filteredActions, query, searchHits]);

  useEffect(() => {
    const needle = query.trim();
    if (!open || needle.length < 2) {
      setSearchHits([]);
      return undefined;
    }
    let cancelled = false;
    const timer = window.setTimeout(() => {
      fetchExperienceSearch(needle)
        .then((response) => {
          if (!cancelled) {
            setSearchHits(response.results ?? []);
          }
        })
        .catch(() => {
          if (!cancelled) {
            setSearchHits([]);
          }
        });
    }, 200);
    return () => {
      cancelled = true;
      window.clearTimeout(timer);
    };
  }, [open, query]);

  useEffect(() => {
    if (!open) {
      setQuery("");
      setActiveIndex(0);
      setSearchHits([]);
      return undefined;
    }
    inputRef.current?.focus();
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        event.preventDefault();
        onClose();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, onClose]);

  useEffect(() => {
    setActiveIndex(0);
  }, [query, searchHits.length]);

  if (!open) {
    return null;
  }

  const runActive = () => {
    const entry = entries[activeIndex];
    if (!entry) {
      return;
    }
    onClose();
    if (entry.kind === "action") {
      entry.action.run();
      return;
    }
    onSearchHit?.(entry.hit);
  };

  return (
    <div className="workspace-overlay" role="presentation" onClick={onClose}>
      <div
        className="workspace-palette glass-panel"
        role="dialog"
        aria-modal="true"
        aria-label="Command palette"
        onClick={(event) => event.stopPropagation()}
      >
        <input
          ref={inputRef}
          className="workspace-palette-input"
          type="search"
          placeholder="Search workspace or jump to mode…"
          aria-label="Command palette search"
          value={query}
          onChange={(event) => setQuery(event.target.value)}
          onKeyDown={(event) => {
            if (event.key === "ArrowDown") {
              event.preventDefault();
              setActiveIndex((index) => Math.min(index + 1, Math.max(entries.length - 1, 0)));
            } else if (event.key === "ArrowUp") {
              event.preventDefault();
              setActiveIndex((index) => Math.max(index - 1, 0));
            } else if (event.key === "Enter") {
              event.preventDefault();
              runActive();
            }
          }}
        />
        <ul className="workspace-palette-list" role="listbox">
          {entries.length === 0 ? (
            <li className="workspace-palette-empty text-sm text-muted">No matching commands</li>
          ) : (
            entries.map((entry, index) => {
              if (entry.kind === "search") {
                const hit = entry.hit;
                return (
                  <li key={`search-${hit.item_id}`}>
                    <button
                      type="button"
                      role="option"
                      aria-selected={index === activeIndex}
                      className={`workspace-palette-item${index === activeIndex ? " workspace-palette-item--active" : ""}`}
                      onMouseEnter={() => setActiveIndex(index)}
                      onClick={runActive}
                    >
                      <span>{hit.title}</span>
                      <span className="text-xs text-muted">{hit.category ?? hit.snippet ?? "search"}</span>
                    </button>
                  </li>
                );
              }
              const action = entry.action;
              return (
                <li key={action.id}>
                  <button
                    type="button"
                    role="option"
                    aria-selected={index === activeIndex}
                    className={`workspace-palette-item${index === activeIndex ? " workspace-palette-item--active" : ""}`}
                    onMouseEnter={() => setActiveIndex(index)}
                    onClick={runActive}
                  >
                    <span>{action.label}</span>
                    {action.hint ? <span className="text-xs text-muted">{action.hint}</span> : null}
                  </button>
                </li>
              );
            })
          )}
        </ul>
      </div>
    </div>
  );
}

export default memo(CommandPalette);
