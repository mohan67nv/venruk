"use client";

import React, { memo, useEffect, useMemo, useRef, useState } from "react";

import {
  COMMAND_PALETTE_GROUP_LABELS,
  type CommandAction,
  type CommandPaletteGroup,
} from "@/lib/keyboard-shortcuts";
import { fetchExperienceSearch, type ExperienceSearchHit } from "@/lib/v1-api";

interface CommandPaletteProps {
  open: boolean;
  actions: CommandAction[];
  onClose: () => void;
  onSearchHit?: (hit: ExperienceSearchHit) => void;
}

type PaletteEntry =
  | { kind: "action"; action: CommandAction; entryId: string }
  | { kind: "search"; hit: ExperienceSearchHit; entryId: string };

function formatHint(hint: string): React.ReactNode {
  if (!hint.includes(" ")) {
    return <kbd className="workspace-palette-kbd">{hint}</kbd>;
  }
  return hint.split(" ").map((part, index) => (
    <kbd key={`${part}-${index}`} className="workspace-palette-kbd">
      {part}
    </kbd>
  ));
}

function CommandPalette({ open, actions, onClose, onSearchHit }: CommandPaletteProps) {
  const [query, setQuery] = useState("");
  const [activeIndex, setActiveIndex] = useState(0);
  const [searchHits, setSearchHits] = useState<ExperienceSearchHit[]>([]);
  const [searchLoading, setSearchLoading] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);
  const listRef = useRef<HTMLUListElement>(null);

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
    const searchEntries: PaletteEntry[] =
      query.trim().length >= 2
        ? searchHits.map((hit) => ({
            kind: "search" as const,
            hit,
            entryId: `search-${hit.item_id}`,
          }))
        : [];
    const actionEntries: PaletteEntry[] = filteredActions.map((action) => ({
      kind: "action" as const,
      action,
      entryId: action.id,
    }));
    return [...searchEntries, ...actionEntries];
  }, [filteredActions, query, searchHits]);

  useEffect(() => {
    const needle = query.trim();
    if (!open || needle.length < 2) {
      setSearchHits([]);
      setSearchLoading(false);
      return undefined;
    }
    let cancelled = false;
    setSearchLoading(true);
    const timer = window.setTimeout(() => {
      fetchExperienceSearch(needle)
        .then((response) => {
          if (!cancelled) {
            setSearchHits(response.results ?? []);
            setSearchLoading(false);
          }
        })
        .catch(() => {
          if (!cancelled) {
            setSearchHits([]);
            setSearchLoading(false);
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
      setSearchLoading(false);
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
  }, [query, searchHits.length, filteredActions.length]);

  useEffect(() => {
    const list = listRef.current;
    if (!list) {
      return;
    }
    const active = list.querySelector(".workspace-palette-item--active");
    if (active instanceof HTMLElement) {
      active.scrollIntoView({ block: "nearest" });
    }
  }, [activeIndex]);

  const runEntry = React.useCallback(
    (index: number) => {
      const entry = entries[index];
      if (!entry) {
        return;
      }
      onClose();
      if (entry.kind === "action") {
        entry.action.run();
        return;
      }
      onSearchHit?.(entry.hit);
    },
    [entries, onClose, onSearchHit],
  );

  const listItems = useMemo(() => {
    if (entries.length === 0) {
      return [
        <li key="empty" className="workspace-palette-empty text-sm text-muted">
          {searchLoading ? "Searching workspace…" : "No matching commands"}
        </li>,
      ];
    }

    const nodes: React.ReactNode[] = [];
    let lastGroup: CommandPaletteGroup | "search" | null = null;

    entries.forEach((entry, index) => {
      const sectionKey = entry.kind === "search" ? "search" : (entry.action.group ?? "workspace");
      if (sectionKey !== lastGroup) {
        if (entry.kind === "search") {
          nodes.push(
            <li key="label-search" className="workspace-palette-group-label" aria-hidden="true">
              Search results
              {searchLoading ? " · searching…" : searchHits.length > 0 ? ` · ${searchHits.length}` : ""}
            </li>,
          );
        } else {
          const group = entry.action.group ?? "workspace";
          nodes.push(
            <li key={`label-${group}`} className="workspace-palette-group-label" aria-hidden="true">
              {COMMAND_PALETTE_GROUP_LABELS[group]}
            </li>,
          );
        }
        lastGroup = sectionKey;
      }

      if (entry.kind === "search") {
        const hit = entry.hit;
        nodes.push(
          <li key={entry.entryId}>
            <button
              id={`command-palette-option-${entry.entryId}`}
              type="button"
              role="option"
              aria-selected={index === activeIndex}
              className={`workspace-palette-item${index === activeIndex ? " workspace-palette-item--active" : ""}`}
              onMouseEnter={() => setActiveIndex(index)}
              onClick={() => runEntry(index)}
            >
              <span>{hit.title}</span>
              <span className="text-xs text-muted">{hit.category ?? hit.snippet ?? "search"}</span>
            </button>
          </li>,
        );
        return;
      }

      const action = entry.action;
      nodes.push(
        <li key={entry.entryId}>
          <button
            id={`command-palette-option-${entry.entryId}`}
            type="button"
            role="option"
            aria-selected={index === activeIndex}
            className={`workspace-palette-item${index === activeIndex ? " workspace-palette-item--active" : ""}`}
            onMouseEnter={() => setActiveIndex(index)}
            onClick={() => runEntry(index)}
          >
            <span>{action.label}</span>
            {action.hint ? (
              <span className="workspace-palette-item-hint">{formatHint(action.hint)}</span>
            ) : null}
          </button>
        </li>,
      );
    });

    return nodes;
  }, [activeIndex, entries, runEntry, searchHits.length, searchLoading]);

  if (!open) {
    return null;
  }

  return (
    <div className="workspace-overlay" role="presentation" onClick={onClose}>
      <div
        className="workspace-palette glass-panel"
        role="dialog"
        aria-modal="true"
        aria-label="Command palette"
        onClick={(event) => event.stopPropagation()}
      >
        <header className="workspace-palette-header">
          <div>
            <h2 className="workspace-palette-title">Command palette</h2>
            <p className="workspace-palette-subtitle text-muted text-sm">
              Jump to a workspace, mode, or action
            </p>
          </div>
          <kbd className="workspace-palette-kbd">Esc</kbd>
        </header>

        <input
          ref={inputRef}
          className="workspace-palette-input"
          type="search"
          placeholder="Search workspace or jump to mode…"
          aria-label="Command palette search"
          aria-controls="command-palette-listbox"
          aria-activedescendant={
            entries[activeIndex] ? `command-palette-option-${entries[activeIndex].entryId}` : undefined
          }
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
              runEntry(activeIndex);
            }
          }}
        />

        <ul
          id="command-palette-listbox"
          ref={listRef}
          className="workspace-palette-list"
          role="listbox"
          aria-label="Command palette results"
        >
          {listItems}
        </ul>

        <footer className="workspace-palette-footer text-xs text-muted">
          <span>
            <kbd className="workspace-palette-kbd">↑</kbd>
            <kbd className="workspace-palette-kbd">↓</kbd> navigate
          </span>
          <span>
            <kbd className="workspace-palette-kbd">Enter</kbd> run
          </span>
          <span>
            <kbd className="workspace-palette-kbd">Esc</kbd> close
          </span>
        </footer>
      </div>
    </div>
  );
}

export default memo(CommandPalette);
