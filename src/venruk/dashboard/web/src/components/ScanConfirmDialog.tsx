"use client";

import React, { memo } from "react";

interface ScanConfirmDialogProps {
  open: boolean;
  onConfirm: () => void;
  onClose: () => void;
}

function ScanConfirmDialog({ open, onConfirm, onClose }: ScanConfirmDialogProps) {
  if (!open) {
    return null;
  }

  return (
    <div className="workspace-overlay" role="presentation" onClick={onClose}>
      <div
        className="workspace-sheet glass-panel"
        role="alertdialog"
        aria-modal="true"
        aria-labelledby="scan-confirm-title"
        aria-describedby="scan-confirm-body"
        onClick={(event) => event.stopPropagation()}
      >
        <h2 id="scan-confirm-title" className="text-lg font-semibold">
          Run a new scan?
        </h2>
        <p id="scan-confirm-body" className="text-sm text-muted" style={{ marginTop: "0.75rem" }}>
          Venruk refreshes workspace intelligence from the CLI. Run{" "}
          <code>venruk scan .</code> in this repository, then reload the dashboard.
        </p>
        <div className="workspace-sheet-actions">
          <button type="button" className="btn btn-primary" onClick={onConfirm}>
            Copy scan command
          </button>
          <button type="button" className="btn btn-secondary" onClick={onClose}>
            Cancel
          </button>
        </div>
      </div>
    </div>
  );
}

export default memo(ScanConfirmDialog);
