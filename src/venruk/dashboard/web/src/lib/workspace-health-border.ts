export type WorkspaceBorderTone = "good" | "warn" | "critical" | "neutral";

const BORDER_TONE_OVERRIDE_KEY = "borderTone";

/** Maps BFF / widget health strings to a border tone. Extend when vulnerability scoring lands. */
export function healthStatusToBorderTone(status: string): WorkspaceBorderTone {
  const key = status.toLowerCase().replace(/\s+/g, "_");
  if (
    key.includes("block") ||
    key === "critical" ||
    key.includes("severe") ||
    key.includes("high") ||
    key.includes("fail")
  ) {
    return "critical";
  }
  if (key === "healthy" || key === "good" || key.includes("pass") || key.includes("clean")) {
    return "good";
  }
  if (
    key === "degraded" ||
    key.includes("approval") ||
    key.includes("warn") ||
    key.includes("medium") ||
    key.includes("stale")
  ) {
    return "warn";
  }
  return "neutral";
}

export function parseBorderToneOverride(raw: string | null): WorkspaceBorderTone | null {
  if (raw === "good" || raw === "warn" || raw === "critical" || raw === "neutral") {
    return raw;
  }
  return null;
}

/**
 * Resolves the workspace canvas border tone.
 * - `?borderTone=good|warn|critical|neutral` overrides for manual testing
 * - Until vulnerability scoring is wired, unknown/neutral defaults to `warn` for a visible demo
 */
export function resolveWorkspaceBorderTone(
  healthStatus: string,
  searchParams: { get: (key: string) => string | null },
): WorkspaceBorderTone {
  const override = parseBorderToneOverride(searchParams.get(BORDER_TONE_OVERRIDE_KEY));
  if (override) {
    return override;
  }

  const mapped = healthStatusToBorderTone(healthStatus);
  if (mapped !== "neutral") {
    return mapped;
  }

  // Placeholder demo tone — replace with real vulnerability rollup later.
  // Use ?borderTone=warn or ?borderTone=critical to preview other states.
  return "good";
}
