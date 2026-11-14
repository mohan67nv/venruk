import { commandPaletteDialog, expect, openCommandPalette, test } from "./fixtures";

test.describe("Wave 3 day-one surfaces", () => {
  test("onboarding wizard renders at /onboarding", async ({ page }) => {
    await page.goto("/onboarding");
    await expect(page.getByRole("heading", { name: "Welcome to Venruk" })).toBeVisible();
    await expect(page.getByRole("button", { name: /Next|Continue/i })).toBeVisible();
  });

  test("notifications center page renders", async ({ page }) => {
    await page.goto("/notifications");
    await expect(page.getByRole("heading", { name: "Notifications" })).toBeVisible({ timeout: 30_000 });
    await expect(page.getByRole("tablist", { name: "Notification filters" })).toBeVisible();
  });

  test("Venruk AI chat panel renders", async ({ page }) => {
    await page.goto("/venruk-ai");
    await expect(page.getByRole("heading", { name: /Venruk AI/i })).toBeVisible({ timeout: 15_000 });
    await expect(page.getByPlaceholder("Ask with workspace context…")).toBeVisible();
  });

  test("finding detail page accepts query id", async ({ page }) => {
    const findingReady = page.waitForResponse(
      (resp) =>
        resp.url().includes("/v1/api/workspace/findings/") &&
        (resp.ok() || resp.status() === 404),
      { timeout: 30_000 },
    );
    await page.goto("/findings/detail?id=__missing__");
    await findingReady;
    await expect(page.getByText("Finding not found", { exact: true })).toBeVisible({
      timeout: 15_000,
    });
  });

  test("command palette shows grouped sections (M024)", async ({ page }) => {
    await page.goto("/engineering");
    await openCommandPalette(page);
    const dialog = commandPaletteDialog(page);
    await expect(dialog.getByText("Navigate", { exact: true })).toBeVisible();
    await expect(dialog.getByText("Face modes", { exact: true })).toBeVisible();
    await expect(dialog.getByText("Export & share", { exact: true })).toBeVisible();
    await expect(dialog.getByRole("option", { name: /Open onboarding wizard/i })).toBeVisible();
  });

  test("executive and trends modes render face shells", async ({ page }) => {
    await page.goto("/engineering?mode=executive&profile=executive");
    await expect(page.locator('[aria-label="Executive hero"]')).toBeVisible({ timeout: 60_000 });

    await page.goto("/engineering?mode=trends");
    await expect(page.locator('[aria-label="Trends hero"]')).toBeVisible({ timeout: 60_000 });
  });
});
