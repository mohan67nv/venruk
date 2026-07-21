import { expect, test } from "@playwright/test";

const paletteShortcut = process.platform === "darwin" ? "Meta+KeyK" : "Control+KeyK";

test.describe("Wave 3 day-one surfaces", () => {
  test("onboarding wizard renders at /onboarding", async ({ page }) => {
    await page.goto("/onboarding");
    await expect(page.getByRole("heading", { name: "Welcome to Venruk" })).toBeVisible();
    await expect(page.getByRole("button", { name: /Next|Continue/i })).toBeVisible();
  });

  test("notifications center page renders", async ({ page }) => {
    const feedReady = page.waitForResponse(
      (resp) => resp.url().includes("/api/workspace/notifications") && resp.ok(),
      { timeout: 30_000 },
    );
    await page.goto("/notifications");
    await feedReady;
    await expect(page.getByRole("heading", { name: "Notifications" })).toBeVisible();
    await expect(page.getByRole("tablist", { name: "Notification filters" })).toBeVisible();
  });

  test("Venruk AI chat panel renders", async ({ page }) => {
    await page.goto("/venruk-ai");
    await expect(page.getByRole("heading", { name: /Venruk AI/i })).toBeVisible({ timeout: 15_000 });
    await expect(page.getByPlaceholder("Ask with workspace context…")).toBeVisible();
  });

  test("finding detail page accepts query id", async ({ page }) => {
    await page.goto("/findings/detail?id=__missing__");
    await expect(page.getByText(/Finding not found|not specified/i).first()).toBeVisible({
      timeout: 15_000,
    });
  });

  test("command palette shows grouped sections (M024)", async ({ page }) => {
    await page.goto("/engineering");
    await page.keyboard.press(paletteShortcut);
    const dialog = page.getByRole("dialog", { name: "Command palette" });
    await expect(dialog).toBeVisible();
    await expect(page.getByText("Navigate")).toBeVisible();
    await expect(page.getByText("Face modes")).toBeVisible();
    await expect(page.getByText("Export & share")).toBeVisible();
    await expect(page.getByRole("button", { name: /Open onboarding wizard/i })).toBeVisible();
  });

  test("executive and trends modes render face shells", async ({ page }) => {
    const executiveReady = page.waitForResponse(
      (resp) => resp.url().includes("/v1/api/workspace/view/executive") && resp.ok(),
      { timeout: 30_000 },
    );
    await page.goto("/engineering?mode=executive&profile=executive");
    await executiveReady;
    await expect(page.locator('[aria-label="Executive hero"]')).toBeVisible({ timeout: 15_000 });

    const trendsReady = page.waitForResponse(
      (resp) => resp.url().includes("/v1/api/workspace/view/trends") && resp.ok(),
      { timeout: 30_000 },
    );
    await page.goto("/engineering?mode=trends");
    await trendsReady;
    await expect(page.locator('[aria-label="Trends hero"]')).toBeVisible({ timeout: 15_000 });
  });
});
