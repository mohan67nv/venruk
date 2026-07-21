import { expect, expectOptionCShell, gotoOrganization, mainWorkspace, test } from "./fixtures";

test.describe("Organization workspace", () => {
  test("portfolio route renders organization shell", async ({ page }) => {
    await gotoOrganization(page, "/organization");
    await expectOptionCShell(page, "Organization");
  });

  test("projects subview loads project list or empty state", async ({ page }) => {
    await gotoOrganization(page, "/organization/projects");
    await expectOptionCShell(page, "Organization");
    await expect(
      mainWorkspace(page)
        .getByRole("table", { name: "Organization projects" })
        .or(mainWorkspace(page).getByText(/No projects in this view|Projects unavailable/i)),
    ).toBeVisible({ timeout: 30_000 });
  });

  test("people subview renders teams panel", async ({ page }) => {
    await gotoOrganization(page, "/organization/people");
    await expect(mainWorkspace(page).getByText(/People|teams|ownership/i).first()).toBeVisible({
      timeout: 30_000,
    });
  });

  test("reports subview renders report filters", async ({ page }) => {
    await gotoOrganization(page, "/organization/reports");
    await expect(page.getByRole("navigation", { name: "Report audience filters" })).toBeVisible({
      timeout: 30_000,
    });
  });
});

test.describe("Knowledge workspace", () => {
  test("knowledge home loads workspace aggregate", async ({ page }) => {
    await page.goto("/knowledge");
    await expect(page.getByRole("heading", { name: "Knowledge" })).toBeVisible({ timeout: 60_000 });
    await expect(mainWorkspace(page).getByRole("link", { name: "View passport" })).toBeVisible({
      timeout: 30_000,
    });
  });

  test("passport drill-down page renders", async ({ page }) => {
    await page.goto("/knowledge/passport");
    await expect(page.getByRole("heading", { name: "Engineering passport" })).toBeVisible({
      timeout: 60_000,
    });
  });

  test("blueprint gallery links to detail when blueprints exist", async ({ page }) => {
    await page.goto("/knowledge");
    await expect(page.getByRole("heading", { name: "Knowledge" })).toBeVisible({ timeout: 60_000 });

    const blueprintLink = mainWorkspace(page).locator('a[href*="/knowledge/blueprint/detail?id="]').first();
    if ((await blueprintLink.count()) === 0) {
      test.skip(true, "No blueprints in fixture workspace");
    }

    await blueprintLink.click();
    await expect(page).toHaveURL(/\/knowledge\/blueprint\/detail\?id=/);
    await expect(page.getByRole("link", { name: "Knowledge" })).toBeVisible();
  });
});
