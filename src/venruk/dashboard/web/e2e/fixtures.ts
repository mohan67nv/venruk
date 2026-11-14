import { expect, test as base, type Page } from "@playwright/test";

/** Unblocks fleet/repository widgets and execution in local E2E. */
const E2E_TIER = "business";
const E2E_TENANT = "e2e-org";

export const test = base.extend({
  context: async ({ browser }, use) => {
    const context = await browser.newContext();
    await use(context);
    await context.close();
  },
  page: async ({ context }, use) => {
    const page = await context.newPage();
    await page.addInitScript(
      ({ tier, tenant }) => {
        window.localStorage.setItem("venruk.tier", tier);
        window.localStorage.setItem("venruk.sidebar.col2Open", "1");
        window.localStorage.setItem("venruk.face.tenant", tenant);
      },
      { tier: E2E_TIER, tenant: E2E_TENANT },
    );

    await page.route("**/v1/api/workspace/segment", async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          status: "ok",
          segment: "organization",
          signals: {
            repo_count: 12,
            team_count: 3,
            tenant_id: E2E_TENANT,
            tier: E2E_TIER,
            fleet_enabled: true,
            org_tenant: true,
          },
        }),
      });
    });

    await use(page);
  },
});

export { expect };

export type WorkspaceNavLabel =
  | "Engineering"
  | "Organization"
  | "Execution"
  | "Knowledge"
  | "Home"
  | "Settings";

export function mainWorkspace(page: Page) {
  return page.locator(".workspace-scroll");
}

/** Wait for segment policy before org/knowledge routes (avoids solo-segment redirect race). */
export async function waitForWorkspaceSegment(page: Page): Promise<void> {
  await page.waitForResponse(
    (resp) => resp.url().includes("/v1/api/workspace/segment") && resp.ok(),
    { timeout: 30_000 },
  );
}

/** Option C two-column sidebar (K-08). */
export async function expectOptionCShell(page: Page, workspace: WorkspaceNavLabel): Promise<void> {
  await expect(page.getByRole("navigation", { name: "Workspace icons" })).toBeVisible();
  await expect(page.getByRole("complementary", { name: `${workspace} navigation` })).toBeVisible();
}

export async function gotoOrganization(
  page: Page,
  path: "/organization" | "/organization/projects" | "/organization/people" | "/organization/reports",
): Promise<void> {
  const segmentReady = waitForWorkspaceSegment(page);
  await page.goto(path);
  await segmentReady;
  await expect(page).toHaveURL(new RegExp(`${path.replace("/", "\\/")}(\\?|$)`));
  await expect(page.getByRole("heading", { name: "Organization", level: 1 })).toBeVisible({
    timeout: 30_000,
  });
}

export async function openCommandPalette(page: Page): Promise<void> {
  const trigger = page.getByRole("button", { name: "Open command palette" });
  await expect(trigger).toBeVisible();
  await trigger.click();
  await expect(page.getByRole("dialog", { name: "Command palette" })).toBeVisible();
}

export async function openCommandPaletteViaKeyboard(page: Page): Promise<void> {
  await page.getByRole("banner").click();
  await page.keyboard.press(process.platform === "darwin" ? "Meta+KeyK" : "Control+KeyK");
  await expect(page.getByRole("dialog", { name: "Command palette" })).toBeVisible();
}

export function commandPaletteDialog(page: Page) {
  return page.getByRole("dialog", { name: "Command palette" });
}
