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
    page.waitForURL("**/quests"),
    page.getByRole("button", { name: "Create Account" }).click(),
  ]);
}

async function publishAndGetPin(page: Page, childName = "Léa"): Promise<string> {
  const publishResp = page.waitForResponse(
    (r) => r.request().method() === "POST" && r.url().includes("/publish/"),
  );
  await page.getByRole("button", { name: "Publier" }).click();
  if ((await page.getByLabel(childName).count()) === 0) {
    await page.getByLabel("Ajouter un enfant").fill(childName);
    await page.getByRole("button", { name: "Ajouter", exact: true }).click();
  }
  await page.getByLabel(childName).check();
  await page.getByRole("button", { name: "Publier la quête" }).click();
  const resp = await publishResp;
  const links = (await resp.json()).share_links as { pin: string }[];
  const pin = links[0].pin;
  expect(pin).toBeTruthy();
  return pin;
}

test("quest versioning: draft, publish, new draft version, republish and retire old PIN", async ({
  page,
}) => {
  const runId = Date.now();
  const email = `version+${runId}@example.com`;

  await register(page, email);

  // ---------------------------------------------------------------------
  // 1. Create a quest and open the builder (auto-creates draft v1)
  // ---------------------------------------------------------------------
  await page.locator("#quest-title").fill("Aventure versionnée");
  await page.locator("#quest-grade").selectOption("CP");
  const createResp = page.waitForResponse(
    (r) => r.request().method() === "POST" && r.url().includes("/quests/"),
  );
  await page.getByRole("button", { name: "Créer la quête" }).click();
  await createResp;

  await page
    .getByRole("listitem")
    .filter({ hasText: "Aventure versionnée" })
    .getByRole("link", { name: "Modifier" })
    .click();
  await page.waitForURL("**/quests/**");

  // Draft v1
  await expect(page.getByText(/Version 1/)).toBeVisible();
  await expect(page.getByText(/Brouillon/)).toBeVisible();

  // Add a challenge
  {
    const postResp = page.waitForResponse(
      (r) => r.request().method() === "POST" && r.url().includes("/challenges/"),
    );
    await page.getByRole("button", { name: "+ Clavier numérique" }).click();
    await postResp;
    await page.locator("#ch-display").fill("Combien font 1 + 1 ?");
    await page.locator("#ch-answer").fill("2");
    const patchResp = page.waitForResponse(
      (r) => r.request().method() === "PATCH" && r.url().includes("/challenges/"),
    );
    await page.getByRole("button", { name: "Enregistrer", exact: true }).click();
    await patchResp;
  }
  await shot(page, "01-draft");

  // ---------------------------------------------------------------------
  // 2. Publish v1
  // ---------------------------------------------------------------------
  const pin1 = await publishAndGetPin(page);
  await shot(page, "02-published-modal");

  await page.getByRole("button", { name: "Fermer" }).click();
  await expect(page.getByText(/Version 1/)).toBeVisible();
  await expect(page.getByText(/Publié/)).toBeVisible();
  await expect(page.getByRole("button", { name: "+ Nouvelle version" })).toBeVisible();
  await shot(page, "02-published");

  // v1 PIN is live
  const v1Page = await page.context().newPage();
  await v1Page.goto(`/play/${pin1}`);
  await expect(v1Page.getByText("Combien font 1 + 1 ?")).toBeVisible();
  await v1Page.close();

  // ---------------------------------------------------------------------
  // 3. Create a new draft version (copies v1)
  // ---------------------------------------------------------------------
  await page.getByRole("button", { name: "+ Nouvelle version" }).click();
  await expect(page.getByText(/Version 2/)).toBeVisible();
  await expect(page.getByText(/Brouillon/)).toBeVisible();
  await shot(page, "03-new-version-draft");

  // Edit the copied challenge to differentiate v2
  {
    const card = page.getByRole("listitem").filter({ hasText: "Combien font 1 + 1 ?" });
    await expect(card).toBeVisible();
    await card.getByRole("button", { name: /Combien font 1 \+ 1 \?/ }).click();
    await page.locator("#ch-display").fill("Combien font 2 + 2 ?");
    await page.locator("#ch-answer").fill("4");
    const patchResp = page.waitForResponse(
      (r) => r.request().method() === "PATCH" && r.url().includes("/challenges/"),
    );
    await page.getByRole("button", { name: "Enregistrer", exact: true }).click();
    await patchResp;
  }
  await shot(page, "03-new-version-edited");

  // ---------------------------------------------------------------------
  // 4. Publish v2 -> v1 becomes archived and its PIN is retired
  // ---------------------------------------------------------------------
  const pin2 = await publishAndGetPin(page);
  expect(pin2).not.toBe(pin1);
  await page.getByRole("button", { name: "Fermer" }).click();
  await expect(page.getByText(/Version 2/)).toBeVisible();
  await expect(page.getByText(/Publié/)).toBeVisible();
  await shot(page, "04-republished");

  // Old PIN is now unreachable
  const oldPage = await page.context().newPage();
  await oldPage.goto(`/play/${pin1}`);
  await expect(oldPage.getByText("Quête introuvable.")).toBeVisible();
  await shot(oldPage, "05-old-pin-archived");
  await oldPage.close();

  // New PIN serves the updated content
  const v2Page = await page.context().newPage();
  await v2Page.goto(`/play/${pin2}`);
  await expect(v2Page.getByText("Combien font 2 + 2 ?")).toBeVisible();
  await shot(v2Page, "06-new-pin-live");
  await v2Page.close();
});
