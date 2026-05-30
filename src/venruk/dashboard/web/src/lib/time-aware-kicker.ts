/** Resolve the reference instant for brief greetings — prefer last scan time. */
export function parseBriefReferenceTime(iso?: string | null): Date {
  if (iso) {
    const parsed = new Date(iso);
    if (!Number.isNaN(parsed.getTime())) {
      return parsed;
    }
  }
  return new Date();
}

function greetingHour(reference: Date): number {
  return reference.getHours();
}

/** Local-time greeting kicker anchored to last scan (falls back to now). */
export function timeAwareBriefKicker(reference: Date = new Date()): string {
  const hour = greetingHour(reference);
  if (hour >= 5 && hour < 12) {
    return "Morning brief";
  }
  if (hour >= 12 && hour < 17) {
    return "Afternoon brief";
  }
  if (hour >= 17 && hour < 21) {
    return "Evening brief";
  }
  return "Night brief";
}

/** Opening phrase for narrative headlines — matches scan-time greetings. */
export function timeAwareGreetingPhrase(reference: Date = new Date()): string {
  const hour = greetingHour(reference);
  if (hour >= 5 && hour < 12) {
    return "This morning";
  }
  if (hour >= 12 && hour < 17) {
    return "This afternoon";
  }
  if (hour >= 17 && hour < 21) {
    return "This evening";
  }
  return "Tonight";
}

/** Replace a stale server-side time greeting with the scan-time greeting. */
export function applyTimeAwareHeadline(
  headline: string,
  reference: Date = new Date(),
): string {
  const phrase = timeAwareGreetingPhrase(reference);
  return headline.replace(/^This morning,/i, `${phrase},`);
}

/** Convenience: derive kicker + headline from an ISO last-scan timestamp. */
export function briefGreetingsFromLastScan(
  headline: string,
  lastScanAt?: string | null,
): { kicker: string; headline: string } {
  const reference = parseBriefReferenceTime(lastScanAt);
  return {
    kicker: timeAwareBriefKicker(reference),
    headline: applyTimeAwareHeadline(headline, reference),
  };
}
