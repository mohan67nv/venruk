"use client";

import React, { useEffect, useId, useRef } from "react";

export interface DrawerProps {
  open: boolean;
  title: string;
  children?: React.ReactNode;
  onClose: () => void;
}

export default function Drawer({ open, title, children, onClose }: DrawerProps) {
  const titleId = useId();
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
    <>
      <div className="vds-drawer-overlay" role="presentation" onClick={onClose} />
      <aside
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        className="vds-drawer"
      >
        <header className="flex items-center justify-between gap-2" style={{ marginBottom: "var(--space-2)" }}>
          <h2 id={titleId} className="font-semibold">
            {title}
          </h2>
          <button ref={closeRef} type="button" className="vds-btn vds-btn--ghost vds-btn--sm" onClick={onClose} aria-label="Close drawer">
            ×
          </button>
        </header>
        {children}
      </aside>
    </>
  );
}
