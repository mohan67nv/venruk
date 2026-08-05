"use client";

import React, { useEffect, useMemo, useRef, useState } from "react";

import { useWorkspaceAuth } from "@/lib/workspace-auth";
import { useAccountEntitlements } from "@/lib/hooks/useAccountEntitlements";
import { useCustomerSegment } from "@/lib/hooks/useCustomerSegment";
import type { Density, ReportProfile } from "@/lib/types";
import { getVenrukTier, setVenrukTier } from "@/lib/v1-api";
import { useVenrukThemeOptional } from "@/vds/themes/ThemeProvider";
import type { VenrukThemeId } from "@/vds/themes";
import { isVenrukThemeId } from "@/vds/themes";

const TENANT_OPTIONS = [
  { id: "default", label: "Default" },
  { id: "acme-corp", label: "Acme Corp" },
  { id: "venruk-labs", label: "Venruk Labs" },
] as const;

const ACCOUNT_TIERS = [
  { id: "free", label: "Free" },
  { id: "pro", label: "Pro" },
  { id: "team", label: "Team" },
  { id: "business", label: "Business" },
  { id: "enterprise", label: "Enterprise" },
] as const;

const PROFILES: Array<{ id: ReportProfile; label: string }> = [
  { id: "developer", label: "Developer" },
  { id: "lead", label: "Lead" },
  { id: "executive", label: "Executive" },
  { id: "compliance", label: "Compliance" },
];

const DENSITIES: Array<{ id: Density; label: string }> = [
  { id: "summary", label: "Summary" },
  { id: "standard", label: "Standard" },
  { id: "forensic", label: "Forensic" },
];

function initialsFromSubject(subject: string): string {
  const base = subject.split("@")[0] ?? subject;
  const parts = base.split(/[._-]+/).filter(Boolean);
  if (parts.length >= 2) {
    return `${parts[0][0] ?? ""}${parts[1][0] ?? ""}`.toUpperCase();
  }
  return base.slice(0, 2).toUpperCase();
}

function ChoiceRow<T extends string>({
  label,
  value,
  options,
  onChange,
}: {
  label: string;
  value: T;
  options: Array<{ id: T; label: string }>;
  onChange: (next: T) => void;
}) {
  return (
    <div className="workspace-profile-row">
      <span className="workspace-profile-row-label">{label}</span>
      <div className="workspace-profile-chips" role="group" aria-label={label}>
        {options.map((option) => (
          <button
            key={option.id}
            type="button"
            className={`workspace-profile-chip${value === option.id ? " workspace-profile-chip--active" : ""}`}
            aria-pressed={value === option.id}
            onClick={() => onChange(option.id)}
          >
            {option.label}
          </button>
        ))}
      </div>
    </div>
  );
}

interface WorkspaceProfileMenuProps {
  profile: ReportProfile;
  density: Density;
  onProfileChange: (profile: ReportProfile) => void;
  onDensityChange: (density: Density) => void;
  onLogout: () => void;
}

export default function WorkspaceProfileMenu({
  profile,
  density,
  onProfileChange,
  onDensityChange,
  onLogout,
}: WorkspaceProfileMenuProps) {
  const auth = useWorkspaceAuth();
  const account = useAccountEntitlements();
  const { policy: segmentPolicy } = useCustomerSegment();
  const themeCtx = useVenrukThemeOptional();
  const [open, setOpen] = useState(false);
  const [accountTier, setAccountTier] = useState(() => getVenrukTier());
  const wrapRef = useRef<HTMLDivElement>(null);
  const initials = useMemo(() => initialsFromSubject(auth.subject), [auth.subject]);

  useEffect(() => {
    setAccountTier(getVenrukTier());
  }, [account.effectiveTier, open]);

  useEffect(() => {
    if (!open) {
      return;
    }
    const onDoc = (event: MouseEvent) => {
      if (!wrapRef.current?.contains(event.target as Node)) {
        setOpen(false);
      }
    };
    document.addEventListener("mousedown", onDoc);
    return () => document.removeEventListener("mousedown", onDoc);
  }, [open]);

  const onAccountTierChange = (next: string) => {
    setVenrukTier(next, { dogfood: true });
    setAccountTier(next);
    window.location.reload();
  };

  return (
    <div className="workspace-profile-menu-wrap" ref={wrapRef}>
      <button
        type="button"
        className="workspace-profile-avatar"
        aria-expanded={open}
        aria-haspopup="dialog"
        title="Account and workspace preferences"
        onClick={() => setOpen((value) => !value)}
      >
        {initials}
      </button>
      {open ? (
        <div className="workspace-profile-panel" role="dialog" aria-label="Account menu">
          <div className="workspace-profile-head">
            <strong>{auth.subject}</strong>
            <span>
              {account.trialActive
                ? `Trial · ${segmentPolicy.segment}${account.trialDaysLeft != null ? ` · ${account.trialDaysLeft}d left` : ""}`
                : `${account.billingTier.charAt(0).toUpperCase()}${account.billingTier.slice(1)} · ${segmentPolicy.segment}`}
            </span>
            <span>
              API tier · {accountTier} · Tenant · {auth.tenantId}
            </span>
          </div>

          <ChoiceRow
            label="Account tier (dogfood)"
            value={accountTier}
            options={[...ACCOUNT_TIERS]}
            onChange={onAccountTierChange}
          />
          <ChoiceRow label="Profile" value={profile} options={PROFILES} onChange={onProfileChange} />
          <ChoiceRow label="Density" value={density} options={DENSITIES} onChange={onDensityChange} />
          {themeCtx ? (
            <ChoiceRow
              label="Theme"
              value={themeCtx.themeId}
              options={themeCtx.themes.map((theme) => ({ id: theme.id, label: theme.label }))}
              onChange={(next) => {
                if (isVenrukThemeId(next)) {
                  themeCtx.setThemeId(next as VenrukThemeId);
                }
              }}
            />
          ) : null}

          <div className="workspace-profile-row">
            <span className="workspace-profile-row-label">Organization</span>
            <div className="workspace-profile-chips" role="group" aria-label="Organization">
              {TENANT_OPTIONS.map((tenant) => (
                <button
                  key={tenant.id}
                  type="button"
                  className={`workspace-profile-chip${
                    auth.tenantId === tenant.id ? " workspace-profile-chip--active" : ""
                  }`}
                  aria-pressed={auth.tenantId === tenant.id}
                  onClick={() => auth.setTenantId(tenant.id)}
                >
                  {tenant.label}
                </button>
              ))}
            </div>
          </div>

          <div className="workspace-profile-actions">
            <button type="button" className="workspace-profile-signout" onClick={onLogout}>
              Sign out
            </button>
          </div>
        </div>
      ) : null}
    </div>
  );
}
