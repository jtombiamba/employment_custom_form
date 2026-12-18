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

test("parent sees per-child detailed notes in the report", async ({ page }) => {
  const runId = Date.now();
  const email = `notes+${runId}@example.com`;

  await register(page, email);

  await page.locator("#quest-title").fill("Quête à notes");
  const createRespPromise = page.waitForResponse(
    (r) => r.request().method() === "POST" && r.url().includes("/quests/"),
  );
  await page.getByRole("button", { name: "Créer la quête" }).click();
  const createResp = await createRespPromise;
  const { id: questId } = (await createResp.json()) as { id: string };

  await page
    .getByRole("listitem")
    .filter({ hasText: "Quête à notes" })
    .getByRole("link", { name: "Modifier" })
    .click();
  await page.waitForURL("**/quests/**");

  {
    const postResp = page.waitForResponse(
      (r) => r.request().method() === "POST" && r.url().includes("/challenges/"),
    );
    await page.getByRole("button", { name: "+ Clavier numérique" }).click();
    await postResp;
    await page.locator("#ch-display").fill("Combien font 4 + 4 ?");
    await page.locator("#ch-topic").fill("addition");
    await page.locator("#ch-answer").fill("8");
    const patchResp = page.waitForResponse(
      (r) => r.request().method() === "PATCH" && r.url().includes("/challenges/"),
    );
    await page.getByRole("button", { name: "Enregistrer", exact: true }).click();
    await patchResp;
  }

  // Publish for a named child and grab the per-child PIN
  const publishResp = page.waitForResponse(
    (r) => r.request().method() === "POST" && r.url().includes("/publish/"),
  );
  await page.getByRole("button", { name: "Publier" }).click();
  await page.getByLabel("Ajouter un enfant").fill("Léa");
  await page.getByRole("button", { name: "Ajouter", exact: true }).click();
  await page.getByLabel("Léa").check();
  await page.getByRole("button", { name: "Publier la quête" }).click();
  const resp = await publishResp;
  const sharePin = (await resp.json()).share_links[0].pin as string;
  expect(sharePin).toBeTruthy();
  await page.getByRole("button", { name: "Fermer" }).click();

  // Child plays: a wrong answer then a correct one on the same question
  const kidPage = await page.context().newPage();
  await kidPage.goto(`/play/${sharePin}`);
  await expect(kidPage.getByText("Combien font 4 + 4 ?")).toBeVisible();

  await kidPage.getByRole("button", { name: "5", exact: true }).click();
  await kidPage.getByRole("button", { name: "Valider" }).click();
  await expect(kidPage.getByText("Pas tout à fait, réessaie ! 💪")).toBeVisible();

  await kidPage.getByRole("button", { name: "8", exact: true }).click();
  await kidPage.getByRole("button", { name: "Valider" }).click();
  await expect(kidPage.getByText("Bravo !")).toBeVisible({ timeout: 5000 });

  // Parent opens the report and expands the child's detailed notes
  await page.getByRole("link", { name: "📊 Rapport" }).click();
  await page.waitForURL(`**/quests/${questId}/report`);

  await expect(page.getByRole("heading", { name: "Notes par enfant" })).toBeVisible();
  await expect(page.getByText("Léa")).toBeVisible();

  await page.getByRole("button", { name: "Notes détaillées" }).click();

  const detail = page.getByTestId("participant-detail");
  await expect(detail.getByText("Détail par question")).toBeVisible();
  await expect(detail.getByText("Combien font 4 + 4 ?")).toBeVisible();
  await expect(detail.getByText(/réponses : 5, 8/)).toBeVisible();
  await expect(detail.getByText("2 essais")).toBeVisible();
  await expect(detail.getByText("1 à refaire")).toBeVisible();
  await expect(detail.getByText("15/15")).toBeVisible();

  await page.screenshot({ path: "test-results/report-notes.png", fullPage: true });
});
