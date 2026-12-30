import { test, expect, Page } from "@playwright/test";

async function register(page: Page, email: string) {
  await page.goto("/auth");
  await page.getByRole("button", { name: "Don't have an account? Sign up" }).click();
  await page.locator("#reg-first-name").fill("Paul");
  await page.locator("#reg-last-name").fill("Parent");
  await page.locator("#reg-email").fill(email);
  await page.locator("#reg-password").fill("password123");
  await Promise.all([
    page.waitForURL("**/quests"),
    page.getByRole("button", { name: "Create Account" }).click(),
  ]);
}

test("dashboard keeps credits visible and moves nav into a kebab menu", async ({ page }) => {
  const runId = Date.now();
  await register(page, `nav+${runId}@example.com`);

  // Credits badge and Recharger stay visible in the header.
  await expect(page.getByTestId("credits-badge")).toBeVisible();
  await expect(page.getByRole("button", { name: "Recharger", exact: true })).toBeVisible();

  // "Mes enfants" and "Déconnexion" only appear once the kebab is opened.
  await expect(page.getByRole("menuitem", { name: "Mes enfants" })).toHaveCount(0);
  await page.getByRole("button", { name: "Menu" }).click();
  await expect(page.getByRole("menuitem", { name: "Mes enfants" })).toBeVisible();
  await expect(page.getByRole("menuitem", { name: "Déconnexion" })).toBeVisible();
});

test("builder drops Retour and reveals Liens in kebab once published", async ({ page }) => {
  const runId = Date.now();
  await register(page, `links+${runId}@example.com`);

  await page.locator("#quest-title").fill("Quête à liens");
  const createResp = page.waitForResponse(
    (r) => r.request().method() === "POST" && r.url().includes("/quests/"),
  );
  await page.getByRole("button", { name: "Créer la quête" }).click();
  await createResp;

  await page
    .getByRole("listitem")
    .filter({ hasText: "Quête à liens" })
    .getByRole("link", { name: "Modifier" })
    .click();
  await page.waitForURL("**/quests/**");

  // "Retour" is gone; "Rapport" and credits remain visible.
  await expect(page.getByRole("link", { name: "Retour" })).toHaveCount(0);
  await expect(page.getByRole("link", { name: "📊 Rapport" })).toBeVisible();
  await expect(page.getByTestId("credits-badge")).toBeVisible();

  // Kebab shows Déconnexion but no Liens before publication.
  await page.getByRole("button", { name: "Menu" }).click();
  await expect(page.getByRole("menuitem", { name: "Liens" })).toHaveCount(0);
  await expect(page.getByRole("menuitem", { name: "Déconnexion" })).toBeVisible();
  await page.keyboard.press("Escape");

  // Add a challenge and publish for one child.
  const addResp = page.waitForResponse(
    (r) => r.request().method() === "POST" && r.url().includes("/challenges/"),
  );
  await page.getByRole("button", { name: "+ Clavier numérique" }).click();
  await addResp;
  await page.locator("#ch-display").fill("Combien font 2 + 2 ?");
  await page.locator("#ch-answer").fill("4");
  const saveResp = page.waitForResponse(
    (r) => r.request().method() === "PATCH" && r.url().includes("/challenges/"),
  );
  await page.getByRole("button", { name: "Enregistrer", exact: true }).click();
  await saveResp;

  await page.getByRole("button", { name: "Publier" }).click();
  await page.getByLabel("Ajouter un enfant").fill("Léa");
  await page.getByRole("button", { name: "Ajouter", exact: true }).click();
  await page.getByLabel("Léa").check();
  await page.getByRole("button", { name: "Publier la quête" }).click();

  // The post-publish share modal opens automatically.
  await expect(page.getByText("Quête publiée ! 🎉")).toBeVisible();
  await page.getByRole("button", { name: "Fermer" }).click();

  // "Liens" now appears in the kebab and reopens the links modal.
  await page.getByRole("button", { name: "Menu" }).click();
  await page.getByRole("menuitem", { name: "Liens" }).click();
  await expect(page.getByText("Liens de la quête")).toBeVisible();
  await expect(page.getByText("Léa")).toBeVisible();
});

test("quest list paginates beyond ten quests", async ({ page }) => {
  const runId = Date.now();
  await register(page, `pagination+${runId}@example.com`);

  for (let index = 0; index < 12; index++) {
    await page.locator("#quest-title").fill(`Quête ${index}`);
    const createResp = page.waitForResponse(
      (r) => r.request().method() === "POST" && r.url().includes("/quests/"),
    );
    await page.getByRole("button", { name: "Créer la quête" }).click();
    await createResp;
  }

  await expect(page.getByRole("navigation", { name: "Pagination" })).toBeVisible();
  await expect(page.getByRole("listitem")).toHaveCount(10);

  await page.getByRole("button", { name: "2", exact: true }).click();
  await expect(page.getByRole("listitem")).toHaveCount(2);
});
