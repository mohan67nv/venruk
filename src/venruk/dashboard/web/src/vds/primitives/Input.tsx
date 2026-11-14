"use client";

import React, { forwardRef } from "react";

export interface InputProps extends React.InputHTMLAttributes<HTMLInputElement> {
  label?: string;
  hint?: string;
  error?: string;
}

const Input = forwardRef<HTMLInputElement, InputProps>(function Input(
  { label, hint, error, id, className, ...props },
  ref,
) {
  const inputId = id ?? (label ? `vds-input-${label.replace(/\s+/g, "-").toLowerCase()}` : undefined);

  return (
    <label className="flex flex-col gap-2" style={{ width: "100%" }}>
      {label ? (
        <span className="text-sm font-medium" id={inputId ? `${inputId}-label` : undefined}>
          {label}
        </span>
      ) : null}
      <input
        ref={ref}
        id={inputId}
        className={`vds-input${className ? ` ${className}` : ""}`}
        aria-invalid={error ? true : undefined}
        aria-describedby={
          [error ? `${inputId}-error` : null, hint ? `${inputId}-hint` : null].filter(Boolean).join(" ") || undefined
        }
        {...props}
      />
      {hint && !error ? (
        <span id={inputId ? `${inputId}-hint` : undefined} className="text-xs text-muted">
          {hint}
        </span>
      ) : null}
      {error ? (
        <span id={inputId ? `${inputId}-error` : undefined} className="text-xs" style={{ color: "var(--danger-default)" }}>
          {error}
        </span>
      ) : null}
    </label>
  );
});

export default Input;
