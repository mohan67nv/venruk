import { expect, test } from "@playwright/test";

test.describe("Engineering dashboard", () => {
  test("engineering route renders workspace shell", async ({ page }) => {
    await page.goto("/engineering");
    await expect(page.getByRole("navigation", { name: "Workspace modes" })).toBeVisible();
    await expect(page.getByRole("navigation", { name: "Engineering workspace views" })).toBeVisible();
  });

  test("decision queue or engineering brief appears when API is warm", async ({ page }) => {
    const viewReady = page.waitForResponse(
      (resp) => resp.url().includes("/v1/api/workspace/view/engineering") && resp.ok(),
      { timeout: 30_000 },
    );
    await page.goto("/engineering");
    await viewReady;
    const main = page.locator(".workspace-scroll");
    await expect(
      main.getByText(/Decision Queue|Engineering Brief|NIGHT BRIEF/i).first(),
    ).toBeVisible({ timeout: 15_000 });
  });

  test("command palette opens with keyboard shortcut", async ({ page }) => {
    await page.goto("/engineering");
    await page.keyboard.press(process.platform === "darwin" ? "Meta+KeyK" : "Control+KeyK");
    await expect(page.getByRole("dialog").or(page.getByPlaceholder(/search/i))).toBeVisible();
  });

  test("engineering layout is usable at 1024px viewport", async ({ page }) => {
    await page.setViewportSize({ width: 1024, height: 768 });
    const viewReady = page.waitForResponse(
      (resp) => resp.url().includes("/v1/api/workspace/view/engineering") && resp.ok(),
      { timeout: 30_000 },
    );
    await page.goto("/engineering");
    await viewReady;
    await expect(page.getByRole("navigation", { name: "Engineering workspace views" })).toBeVisible();
    await expect(page.locator(".workspace-scroll").getByText(/Decision Queue|NIGHT BRIEF/i).first()).toBeVisible({
      timeout: 15_000,
    });
  });
});
