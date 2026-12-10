"use client";

import { useCallback, useEffect, useMemo, useState } from "react";

import {
  headerTierForEffective,
  tierEntitlementsFor,
  type AccountEntitlementsPayload,
  type TierEntitlements,
} from "@/lib/entitlements";
import { fetchAccountEntitlements, recordFeatureUsage, setVenrukTier } from "@/lib/v1-api";

export interface AccountEntitlementsState {
  loading: boolean;
  error: string | null;
  payload: AccountEntitlementsPayload | null;
  entitlements: TierEntitlements;
  effectiveTier: string;
  billingTier: string;
  trialActive: boolean;
  trialDaysLeft: number | null;
  refresh: () => Promise<void>;
  touchFeature: (feature: string) => Promise<void>;
}

const DEFAULT_ENTITLEMENTS = tierEntitlementsFor("pro");

export function useAccountEntitlements(): AccountEntitlementsState {
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [payload, setPayload] = useState<AccountEntitlementsPayload | null>(null);

  const refresh = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const next = await fetchAccountEntitlements();
      setPayload(next);
      const dogfoodOverride =
        typeof window !== "undefined" ? window.localStorage.getItem("venruk.dogfood.tier") : null;
      if (!dogfoodOverride) {
        setVenrukTier(headerTierForEffective(next.effective_tier));
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load entitlements");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  const touchFeature = useCallback(async (feature: string) => {
    await recordFeatureUsage(feature);
    await refresh();
  }, [refresh]);

  const entitlements = payload?.entitlements ?? DEFAULT_ENTITLEMENTS;
  const effectiveTier = payload?.effective_tier ?? "free";
  const billingTier = payload?.billing_tier ?? "free";
  const trialActive = payload?.trial_active ?? false;
  const trialDaysLeft = payload?.trial_days_left ?? null;

  return useMemo(
    () => ({
      loading,
      error,
      payload,
      entitlements,
      effectiveTier,
      billingTier,
      trialActive,
      trialDaysLeft,
      refresh,
      touchFeature,
    }),
    [
      loading,
      error,
      payload,
      entitlements,
      effectiveTier,
      billingTier,
      trialActive,
      trialDaysLeft,
      refresh,
      touchFeature,
    ],
  );
}
