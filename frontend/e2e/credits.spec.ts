import { test, expect, Page } from "@playwright/test";

const ARTIFACTS = "test-results/screenshots";

async function shot(page: Page, name: string) {
  await page.screenshot({ path: `${ARTIFACTS}/${name}.png`, fullPage: true });
}

async function register(page: Page, email: string) {
  await page.goto("/auth");
  await page.getByRole("button", { name: "Don't have an account? Sign up" }).click();
  await page.locator("#reg-first-name").fill("Paul");
  await page.locator("#reg-last-name").fill("Parent");
  await page.locator("#reg-email").fill(email);
  await page.locator("#reg-password").fill("password123");
  await Promise.all([
    page.waitForURL("**/dashboard"),
    page.getByRole("button", { name: "Create Account" }).click(),
  ]);
}

test("parent tops up credits, hits the 24h cooldown, and logs out", async ({ page }) => {
  const runId = Date.now();
  const email = `credits+${runId}@example.com`;

  await register(page, email);
  await page.getByRole("link", { name: /Quêtes/ }).click();
  await page.waitForURL("**/quests");

  const badge = page.getByTestId("credits-badge");
  await expect(badge).toHaveText("🎫 100 crédits");
  await shot(page, "credits-initial");

  // Creating a quest consumes one credit.
  await page.locator("#quest-title").fill("Quête crédits");
  const createResp = page.waitForResponse(
    (r) => r.request().method() === "POST" && r.url().includes("/quests/"),
  );
  await page.getByRole("button", { name: "Créer la quête" }).click();
  await createResp;
  await expect(badge).toHaveText("🎫 99 crédits");
  await shot(page, "credits-after-create");

  // Open the top-up dialog and confirm the beta message is shown.
  await page.getByRole("button", { name: "Recharger", exact: true }).click();
  await expect(page.getByText(/phase de bêta testing/)).toBeVisible();
  await shot(page, "credits-topup-modal");

  // Top up resets the balance back to 100.
  const topupResp = page.waitForResponse(
    (r) => r.request().method() === "POST" && r.url().includes("/auth/topup/"),
  );
  await page.getByRole("button", { name: "Recharger 100 crédits" }).click();
  await topupResp;
  await expect(badge).toHaveText("🎫 100 crédits");

  // A second top-up within 24 hours is rejected.
  await page.getByRole("button", { name: "Recharger", exact: true }).click();
  await expect(page.getByText(/phase de bêta testing/)).toBeVisible();
  await page.getByRole("button", { name: "Recharger 100 crédits" }).click();
  await expect(page.getByText(/Recharge déjà effectuée récemment/)).toBeVisible();
  await shot(page, "credits-topup-cooldown");
  await page.getByRole("button", { name: "Annuler" }).click();

  // Log out from the quests-only screen (Déconnexion lives in the kebab menu).
  await page.getByRole("button", { name: "Menu" }).click();
  await page.getByRole("menuitem", { name: "Déconnexion" }).click();
  await page.waitForURL("**/auth");
  await expect(page.getByText("Sign in to your account")).toBeVisible();
  await shot(page, "credits-logged-out");
});
