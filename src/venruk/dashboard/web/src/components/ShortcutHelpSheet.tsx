"use client";

import React, { memo, useEffect, useRef } from "react";

import { SHORTCUT_HELP_ROWS } from "@/lib/keyboard-shortcuts";

interface ShortcutHelpSheetProps {
  open: boolean;
  onClose: () => void;
}

function ShortcutHelpSheet({ open, onClose }: ShortcutHelpSheetProps) {
  const dialogRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!open) {
      return undefined;
    }
    dialogRef.current?.focus();
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        event.preventDefault();
        onClose();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, onClose]);

  if (!open) {
    return null;
  }

  return (
    <div className="workspace-overlay" role="presentation" onClick={onClose}>
      <div
        ref={dialogRef}
        className="workspace-sheet glass-panel"
        role="dialog"
        aria-modal="true"
        aria-labelledby="shortcut-help-title"
        tabIndex={-1}
        onClick={(event) => event.stopPropagation()}
      >
        <header className="workspace-sheet-header">
          <h2 id="shortcut-help-title" className="text-lg font-semibold">
            Keyboard shortcuts
          </h2>
          <button type="button" className="btn btn-secondary" onClick={onClose}>
            Close
          </button>
        </header>
        <table className="workspace-shortcut-table">
          <thead>
            <tr>
              <th scope="col">Keys</th>
              <th scope="col">Action</th>
            </tr>
          </thead>
          <tbody>
            {SHORTCUT_HELP_ROWS.map((row) => (
              <tr key={row.keys}>
                <td>
                  <kbd>{row.keys}</kbd>
                </td>
                <td>{row.action}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

export default memo(ShortcutHelpSheet);
