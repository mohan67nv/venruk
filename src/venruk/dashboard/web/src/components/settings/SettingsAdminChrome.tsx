"use client";

import React from "react";

import Card from "@/vds/primitives/Card";
import ErrorState from "@/vds/primitives/ErrorState";
import Skeleton from "@/vds/primitives/Skeleton";

export function SettingsPageHeader({
  title,
  subtitle,
}: {
  title: string;
  subtitle: string;
}) {
  return (
    <header>
      <h1 className="text-xl font-bold" style={{ margin: 0 }}>
        {title}
      </h1>
      <p className="text-muted" style={{ marginTop: "var(--space-1)" }}>
        {subtitle}
      </p>
    </header>
  );
}

export function SettingsLoadGate({
  isLoading,
  isError,
  error,
  onRetry,
  children,
}: {
  isLoading: boolean;
  isError: boolean;
  error: unknown;
  onRetry: () => void;
  children: React.ReactNode;
}) {
  if (isLoading) {
    return (
      <div style={{ display: "grid", gap: "var(--space-2)" }}>
        <Skeleton lines={2} />
        <Skeleton lines={5} />
      </div>
    );
  }
  if (isError) {
    return (
      <ErrorState
        title="Settings admin unavailable"
        message={
          error instanceof Error
            ? error.message
            : "Requires Team+/Business+ tier or authenticated session."
        }
        onRetry={onRetry}
      />
    );
  }
  return <>{children}</>;
}

export function SettingsStatRow({
  label,
  value,
}: {
  label: string;
  value: React.ReactNode;
}) {
  return (
    <Card className="glass-panel">
      <p className="text-muted text-sm" style={{ margin: 0 }}>
        {label}
      </p>
      <strong style={{ fontSize: "1.25rem" }}>{value}</strong>
    </Card>
  );
}
