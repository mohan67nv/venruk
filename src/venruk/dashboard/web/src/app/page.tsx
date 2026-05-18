"use client";

import React, { Suspense } from "react";

import WorkspaceShell from "@/components/WorkspaceShell";

export default function Home() {
  return (
    <Suspense fallback={<div className="text-muted" style={{ padding: "2rem" }}>Loading workspace…</div>}>
      <WorkspaceShell />
    </Suspense>
  );
}
