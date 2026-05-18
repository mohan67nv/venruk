import React from "react";

interface ErrorStateProps {
  title: string;
  message?: string;
  onRetry?: () => void;
  className?: string;
}

export default function ErrorState({ title, message, onRetry, className }: ErrorStateProps) {
  return (
    <div className={`vds-error-state${className ? ` ${className}` : ""}`} role="alert">
      <div className="font-semibold">{title}</div>
      {message ? <div className="text-sm text-muted">{message}</div> : null}
      {onRetry ? (
        <button type="button" className="btn btn-secondary" style={{ marginTop: "0.75rem" }} onClick={onRetry}>
          Retry
        </button>
      ) : null}
    </div>
  );
}
