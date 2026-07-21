"use client";

import React from "react";

import { useWorkspaceAuth } from "@/lib/workspace-auth";

const TENANT_OPTIONS = [
  { id: "default", label: "Default workspace" },
  { id: "acme-corp", label: "Acme Corp" },
  { id: "venruk-labs", label: "Venruk Labs" },
];

export default function OrgSwitcher() {
  const auth = useWorkspaceAuth();

  return (
    <label className="text-xs text-muted" style={{ display: "flex", flexDirection: "column", gap: "0.35rem" }}>
      Organization
      <select
        className="btn btn-secondary"
        style={{ width: "100%" }}
        value={auth.tenantId}
        onChange={(event) => auth.setTenantId(event.target.value)}
        aria-label="Select organization"
      >
        {TENANT_OPTIONS.map((tenant) => (
          <option key={tenant.id} value={tenant.id}>
            {tenant.label}
          </option>
        ))}
      </select>
    </label>
  );
}
