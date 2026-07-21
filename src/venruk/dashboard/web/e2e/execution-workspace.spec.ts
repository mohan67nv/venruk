import { expect, expectOptionCShell, test } from "./fixtures";

test.describe("Execution workspace", () => {
  test("execution route renders workspace shell", async ({ page }) => {
    await page.goto("/execution");
    await expectOptionCShell(page, "Execution");
    await expect(page.getByRole("heading", { name: "Execution", level: 1 })).toBeVisible();
  });

  test("execution queue and timeline panels appear", async ({ page }) => {
    await page.goto("/execution");
    await expect(
      page.getByLabel("Execution remediation queue").or(page.getByText(/No fix suggestions yet/i)),
    ).toBeVisible({ timeout: 30_000 });
    await expect(
      page.getByLabel("Execution timeline").or(page.getByText("Select a fix suggestion", { exact: true })),
    ).toBeVisible();
    await expect(
      page.getByLabel("Validation status").or(page.getByText(/No validation yet/i)),
    ).toBeVisible();
  });

  test("finding context deep-link shows finding id banner", async ({ page }) => {
    await page.goto("/execution?finding_id=test-finding-1");
    await expect(page.getByText(/Finding context:/i)).toBeVisible({ timeout: 15_000 });
    await expect(page.getByText("test-finding-1")).toBeVisible();
  });

  test("engineering fix now navigates to execution with finding context", async ({ page }) => {
    await page.goto("/engineering");
    await expect(page.getByText(/Decision Queue|Morning brief/i).first()).toBeVisible({ timeout: 60_000 });

    const fixButton = page.getByRole("button", { name: /Fix now/i }).first();
    if ((await fixButton.count()) === 0) {
      test.skip(true, "No decision queue items in fixture workspace");
    }

    await fixButton.click();
    await expect(page).toHaveURL(/\/execution(\?|$)/, { timeout: 15_000 });
    await expect(page.getByRole("heading", { name: "Execution", level: 1 })).toBeVisible();
  });
});
