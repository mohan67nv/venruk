/** P-05 K-10 — Day-One onboarding completion (M023). */

export const ONBOARDING_STORAGE_KEY = "venruk.onboarding.v1.completed";

export function isOnboardingCompleted(): boolean {
  if (typeof window === "undefined") {
    return true;
  }
  try {
    return window.localStorage.getItem(ONBOARDING_STORAGE_KEY) === "true";
  } catch {
    return false;
  }
}

export function markOnboardingCompleted(): void {
  if (typeof window === "undefined") {
    return;
  }
  try {
    window.localStorage.setItem(ONBOARDING_STORAGE_KEY, "true");
  } catch {
    /* ignore quota / private mode */
  }
}

export function resetOnboardingCompleted(): void {
  if (typeof window === "undefined") {
    return;
  }
  try {
    window.localStorage.removeItem(ONBOARDING_STORAGE_KEY);
  } catch {
    /* ignore */
  }
}
