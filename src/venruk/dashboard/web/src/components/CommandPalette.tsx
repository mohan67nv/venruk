"use client";

import React, { memo, useEffect, useMemo, useRef, useState } from "react";

import type { CommandAction } from "@/lib/keyboard-shortcuts";

interface CommandPaletteProps {
  open: boolean;
  actions: CommandAction[];
  onClose: () => void;
}

function CommandPalette({ open, actions, onClose }: CommandPaletteProps) {
  const [query, setQuery] = useState("");
  const [activeIndex, setActiveIndex] = useState(0);
  const inputRef = useRef<HTMLInputElement>(null);

  const filtered = useMemo(() => {
    const needle = query.trim().toLowerCase();
    if (!needle) {
      return actions;
    }
    return actions.filter((action) => {
      const haystack = `${action.label} ${action.hint ?? ""} ${action.keywords ?? ""}`.toLowerCase();
      return haystack.includes(needle);
    });
  }, [actions, query]);

  useEffect(() => {
    if (!open) {
      setQuery("");
      setActiveIndex(0);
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
  }, [query]);

  if (!open) {
    return null;
  }

  const runActive = () => {
    const action = filtered[activeIndex];
    if (!action) {
      return;
    }
    onClose();
    action.run();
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
          placeholder="Jump to mode or action…"
          aria-label="Command palette search"
          value={query}
          onChange={(event) => setQuery(event.target.value)}
          onKeyDown={(event) => {
            if (event.key === "ArrowDown") {
              event.preventDefault();
              setActiveIndex((index) => Math.min(index + 1, Math.max(filtered.length - 1, 0)));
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
          {filtered.length === 0 ? (
            <li className="workspace-palette-empty text-sm text-muted">No matching commands</li>
          ) : (
            filtered.map((action, index) => (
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
            ))
          )}
        </ul>
      </div>
    </div>
  );
}

export default memo(CommandPalette);
