import { test, expect, Page } from "@playwright/test";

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

test("parent creates a quest and sees it listed", async ({ page }) => {
  const runId = Date.now();
  const email = `parent+${runId}@example.com`;

  await register(page, email);

  await page.getByRole("link", { name: /Quêtes/ }).click();
  await page.waitForURL("**/quests");

  await expect(page.getByText("Mes Quêtes d'Apprentissage")).toBeVisible();
  await expect(page.getByText("Aucune quête pour le moment.")).toBeVisible();

  await page.locator("#quest-title").fill("Aventure de maths CE1");
  await page.locator("#quest-desc").fill("Additions et soustractions");
  await page.locator("#quest-grade").selectOption("CE1");
  await page.locator("#quest-subject").selectOption("math");

  const createResp = page.waitForResponse(
    (r) => r.request().method() === "POST" && r.url().includes("/quests/"),
  );
  await page.getByRole("button", { name: "Créer la quête" }).click();
  await createResp;

  const questItem = page.getByRole("listitem").filter({ hasText: "Aventure de maths CE1" });
  await expect(questItem).toBeVisible();
  await expect(questItem.getByText("CE1 (7-8 ans)")).toBeVisible();
  await expect(questItem.getByText("Mathématiques")).toBeVisible();
  await expect(questItem.getByText("Brouillon")).toBeVisible();
});
