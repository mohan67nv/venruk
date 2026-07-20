import { expect, test } from "@playwright/test";

test.describe("Execution workspace", () => {
  test("execution route renders workspace shell", async ({ page }) => {
    await page.goto("/execution");
    await expect(page.getByRole("navigation", { name: "Workspace modes" })).toBeVisible();
    await expect(page.getByRole("heading", { name: "Execution" })).toBeVisible();
  });

  test("execution queue and timeline panels appear", async ({ page }) => {
    await page.goto("/execution");
    await expect(page.getByLabel("Execution remediation queue").or(page.getByText(/No fix suggestions yet/i))).toBeVisible({
      timeout: 15_000,
    });
    await expect(page.getByLabel("Execution timeline")).toBeVisible();
    await expect(page.getByLabel("Validation status")).toBeVisible();
  });

  test("finding context deep-link shows finding id banner", async ({ page }) => {
    await page.goto("/execution?finding_id=test-finding-1");
    await expect(page.getByText(/Finding context:/i)).toBeVisible({ timeout: 15_000 });
    await expect(page.getByText("test-finding-1")).toBeVisible();
  });

  test("engineering fix now navigates to execution with finding context", async ({ page }) => {
    const viewReady = page.waitForResponse(
      (resp) => resp.url().includes("/v1/api/workspace/view/engineering") && resp.ok(),
      { timeout: 30_000 },
    );
    await page.goto("/engineering");
    await viewReady;

    const fixButton = page.getByRole("button", { name: /Fix now/i }).first();
    if ((await fixButton.count()) === 0) {
      test.skip(true, "No decision queue items in fixture workspace");
    }

    await fixButton.click();
    await expect(page).toHaveURL(/\/execution(\?|$)/, { timeout: 15_000 });
    await expect(page.getByRole("heading", { name: "Execution" })).toBeVisible();
  });
});
