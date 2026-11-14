import { expect, expectOptionCShell, mainWorkspace, openCommandPaletteViaKeyboard, test } from "./fixtures";

test.describe("Engineering dashboard", () => {
  test("engineering route renders workspace shell", async ({ page }) => {
    await page.goto("/engineering");
    await expectOptionCShell(page, "Engineering");
  });

  test("decision queue or engineering brief appears when API is warm", async ({ page }) => {
    await page.goto("/engineering");
    await expect(
      mainWorkspace(page).getByText(/Decision Queue|Morning brief|Engineering [Bb]rief/i).first(),
    ).toBeVisible({ timeout: 60_000 });
  });

  test("command palette opens with keyboard shortcut", async ({ page }) => {
    await page.goto("/engineering");
    await openCommandPaletteViaKeyboard(page);
  });

  test("engineering layout is usable at 1024px viewport", async ({ page }) => {
    await page.setViewportSize({ width: 1024, height: 768 });
    await page.goto("/engineering");
    await expectOptionCShell(page, "Engineering");
    await expect(mainWorkspace(page).getByText(/Decision Queue|Morning brief/i).first()).toBeVisible({
      timeout: 60_000,
    });
  });
});
