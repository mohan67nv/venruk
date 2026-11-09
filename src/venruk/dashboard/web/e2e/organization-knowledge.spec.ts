import { expect, test } from "@playwright/test";

test.describe("Organization workspace", () => {
  test("portfolio route renders organization shell", async ({ page }) => {
    const fleetReady = page.waitForResponse(
      (resp) => resp.url().includes("/v1/api/workspace/view/fleet") && resp.ok(),
      { timeout: 30_000 },
    );
    await page.goto("/organization");
    await fleetReady;
    await expect(page.getByRole("heading", { name: "Organization" })).toBeVisible();
    await expect(page.getByRole("navigation", { name: "Organization workspace views" })).toBeVisible();
  });

  test("projects subview loads project list or empty state", async ({ page }) => {
    await page.goto("/organization/projects");
    await expect(page.getByRole("navigation", { name: "Organization workspace views" })).toBeVisible();
    await expect(
      page.getByText(/Projects|Select a project|No projects/i).first(),
    ).toBeVisible({ timeout: 15_000 });
  });

  test("people subview renders teams panel", async ({ page }) => {
    const peopleReady = page.waitForResponse(
      (resp) => resp.url().includes("/v1/api/organization/teams") && resp.ok(),
      { timeout: 30_000 },
    );
    await page.goto("/organization/people");
    await peopleReady;
    await expect(page.getByRole("heading", { name: "Organization" })).toBeVisible();
    await expect(page.getByText(/People|teams|ownership/i).first()).toBeVisible({ timeout: 15_000 });
  });

  test("reports subview renders report filters", async ({ page }) => {
    await page.goto("/organization/reports");
    await expect(page.getByRole("tablist", { name: "Report audience filters" })).toBeVisible({
      timeout: 15_000,
    });
  });
});

test.describe("Knowledge workspace", () => {
  test("knowledge home loads workspace aggregate", async ({ page }) => {
    const knowledgeReady = page.waitForResponse(
      (resp) => resp.url().includes("/v1/api/workspace/knowledge") && resp.ok(),
      { timeout: 30_000 },
    );
    await page.goto("/knowledge");
    await knowledgeReady;
    await expect(page.getByRole("heading", { name: "Knowledge" })).toBeVisible();
    await expect(page.getByRole("link", { name: "View passport" })).toBeVisible();
  });

  test("passport drill-down page renders", async ({ page }) => {
    const passportReady = page.waitForResponse(
      (resp) => resp.url().includes("/v1/api/product/knowledge/passport") && resp.ok(),
      { timeout: 30_000 },
    );
    await page.goto("/knowledge/passport");
    await passportReady;
    await expect(page.getByRole("heading", { name: "Engineering passport" })).toBeVisible({
      timeout: 15_000,
    });
  });

  test("blueprint gallery links to detail when blueprints exist", async ({ page }) => {
    const knowledgeReady = page.waitForResponse(
      (resp) => resp.url().includes("/v1/api/workspace/knowledge") && resp.ok(),
      { timeout: 30_000 },
    );
    await page.goto("/knowledge");
    await knowledgeReady;

    const blueprintLink = page.locator('a[href*="/knowledge/blueprint/detail?id="]').first();
    if ((await blueprintLink.count()) === 0) {
      test.skip(true, "No blueprints in fixture workspace");
    }

    await blueprintLink.click();
    await expect(page).toHaveURL(/\/knowledge\/blueprint\/detail\?id=/);
    await expect(page.getByRole("link", { name: "Knowledge" })).toBeVisible();
  });
});
