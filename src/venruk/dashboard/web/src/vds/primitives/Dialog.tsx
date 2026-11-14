"use client";

import React, { useEffect, useId, useRef } from "react";

export interface DialogProps {
  open: boolean;
  title: string;
  description?: string;
  children?: React.ReactNode;
  onClose: () => void;
}

export default function Dialog({ open, title, description, children, onClose }: DialogProps) {
  const titleId = useId();
  const descId = useId();
  const closeRef = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    if (!open) return;
    closeRef.current?.focus();
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, onClose]);

  if (!open) return null;

  return (
    <div className="vds-dialog-overlay" role="presentation" onClick={onClose}>
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        aria-describedby={description ? descId : undefined}
        className="vds-dialog"
        onClick={(event) => event.stopPropagation()}
      >
        <header className="flex items-center justify-between gap-2" style={{ marginBottom: "var(--space-2)" }}>
          <h2 id={titleId} className="font-semibold text-lg">
            {title}
          </h2>
          <button ref={closeRef} type="button" className="vds-btn vds-btn--ghost vds-btn--sm" onClick={onClose} aria-label="Close dialog">
            ×
          </button>
        </header>
        {description ? (
          <p id={descId} className="text-sm text-muted" style={{ marginBottom: "var(--space-2)" }}>
            {description}
          </p>
        ) : null}
        {children}
      </div>
    </div>
  );
}
