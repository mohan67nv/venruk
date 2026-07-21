import { defineConfig, devices } from "@playwright/test";

const baseURL = process.env.FACE_E2E_BASE_URL ?? "http://127.0.0.1:8010";

export default defineConfig({
  testDir: "./e2e",
  timeout: 60_000,
  expect: { timeout: 15_000 },
  fullyParallel: false,
  workers: 1,
  retries: process.env.CI ? 1 : 0,
  reporter: [["list"]],
  use: {
    baseURL,
    trace: "on-first-retry",
    ...devices["Desktop Chrome"],
  },
  webServer: process.env.FACE_E2E_SKIP_SERVER
    ? undefined
    : {
        command: "cd ../../../../ && uv run venruk dashboard --port 8010",
        url: `${baseURL}/engineering`,
        reuseExistingServer: true,
        timeout: 120_000,
      },
});
