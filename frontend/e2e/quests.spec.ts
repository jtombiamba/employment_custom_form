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

test("parent builds a quest with math and handwriting challenges", async ({ page }) => {
  const runId = Date.now();
  const email = `builder+${runId}@example.com`;

  await register(page, email);

  await page.getByRole("link", { name: /Quêtes/ }).click();
  await page.waitForURL("**/quests");

  await page.locator("#quest-title").fill("Aventure de lecture");
  await page.locator("#quest-grade").selectOption("CP");
  const createResp = page.waitForResponse(
    (r) => r.request().method() === "POST" && r.url().includes("/quests/"),
  );
  await page.getByRole("button", { name: "Créer la quête" }).click();
  await createResp;

  const questItem = page.getByRole("listitem").filter({ hasText: "Aventure de lecture" });
  await questItem.getByRole("link", { name: "Modifier" }).click();
  await page.waitForURL("**/quests/**");

  await expect(page.getByText("Aucun défi pour le moment.")).toBeVisible();

  // --- Add a multiple-choice reading challenge ---
  {
    const postResp = page.waitForResponse(
      (r) => r.request().method() === "POST" && r.url().includes("/challenges/"),
    );
    await page.getByRole("button", { name: "+ Choix multiple" }).click();
    await postResp;

    await page.locator("#ch-subject").selectOption("reading");
    await page.locator("#ch-topic").fill("compréhension");
    await page
      .locator("#ch-display")
      .fill("Léo a pris son parapluie et ses bottes. Quel temps fait-il ?");
    await page.locator("#ch-hint").fill("Pense à quand on porte un parapluie.");

    await page.getByRole("button", { name: "+ Ajouter une réponse" }).click();
    await page.getByRole("button", { name: "+ Ajouter une réponse" }).click();

    await page.getByLabel("Option 1").fill("Soleil");
    await page.getByLabel("Option 2").fill("Pluie");
    await page.locator("#ch-answer").fill("opt_b");

    const patchResp = page.waitForResponse(
      (r) => r.request().method() === "PATCH" && r.url().includes("/challenges/"),
    );
    await page.getByRole("button", { name: "Enregistrer", exact: true }).click();
    await patchResp;
  }

  // --- Add a handwriting math challenge ---
  {
    const postResp = page.waitForResponse(
      (r) => r.request().method() === "POST" && r.url().includes("/challenges/"),
    );
    await page.getByRole("button", { name: "+ Ardoise d'écriture" }).click();
    await postResp;

    await page.locator("#ch-display").fill("14 - 6 = ?");
    await page.locator("#ch-spoken").fill("Quatorze moins six égale quoi ?");
    await page.locator("#ch-answer").fill("8");
    await page.locator("#ch-aliases").fill("8, huit");

    const patchResp = page.waitForResponse(
      (r) => r.request().method() === "PATCH" && r.url().includes("/challenges/"),
    );
    await page.getByRole("button", { name: "Enregistrer", exact: true }).click();
    await patchResp;
  }

  const handwritingCard = page.getByRole("listitem").filter({ hasText: "14 - 6 = ?" });
  await expect(handwritingCard).toBeVisible();
  await expect(handwritingCard.getByText("Ardoise d'écriture")).toBeVisible();

  const choiceCard = page.getByRole("listitem").filter({ hasText: "Léo a pris son parapluie" });
  await expect(choiceCard).toBeVisible();
  await expect(choiceCard.getByText("Choix multiple")).toBeVisible();
});
