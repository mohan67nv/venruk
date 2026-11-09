import { expect, test } from "@playwright/test";

test.describe("M004 repository graph lenses", () => {
  test("repository mode renders interactive graph lens tabs", async ({ page }) => {
    const viewReady = page.waitForResponse(
      (resp) => resp.url().includes("/v1/api/workspace/view/repository") && resp.ok(),
      { timeout: 30_000 },
    );
    await page.goto("/engineering?mode=repository");
    await viewReady;

    await expect(page.getByRole("tablist", { name: "Graph lenses" })).toBeVisible({
      timeout: 15_000,
    });
    await expect(page.getByRole("tab", { name: "Dependencies" })).toBeVisible();
    await expect(page.getByRole("tab", { name: "Structure" })).toBeVisible();
  });

  test("switching graph lens updates the active tab", async ({ page }) => {
    const viewReady = page.waitForResponse(
      (resp) => resp.url().includes("/v1/api/workspace/view/repository") && resp.ok(),
      { timeout: 30_000 },
    );
    await page.goto("/engineering?mode=repository");
    await viewReady;

    const securityTab = page.getByRole("tab", { name: "Security" });
    if ((await securityTab.count()) === 0) {
      test.skip(true, "Security lens tab not present in fixture");
    }

    await securityTab.click();
    await expect(securityTab).toHaveAttribute("aria-selected", "true");
  });
});
