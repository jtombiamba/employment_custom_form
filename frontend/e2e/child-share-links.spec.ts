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

async function addChild(page: Page, name: string) {
  await page.getByLabel("Prénom de l'enfant").fill(name);
  await page.getByRole("button", { name: "Ajouter", exact: true }).click();
  await expect(page.getByText(name)).toBeVisible();
}

test("parent shares one link per child and each link identifies its child", async ({ page }) => {
  const runId = Date.now();
  const email = `children+${runId}@example.com`;

  await register(page, email);

  // 1. Define two children in the profile modal (opened from the kebab menu)
  await page.getByRole("button", { name: "Menu" }).click();
  await page.getByRole("menuitem", { name: "Mes enfants" }).click();
  await addChild(page, "Léa");
  await addChild(page, "Tom");
  await page.getByRole("button", { name: "Fermer" }).click();

  // 2. Create a quest with a single challenge
  await page.locator("#quest-title").fill("Quête par enfant");
  const createRespPromise = page.waitForResponse(
    (r) => r.request().method() === "POST" && r.url().includes("/quests/"),
  );
  await page.getByRole("button", { name: "Créer la quête" }).click();
  const createResp = await createRespPromise;
  const created = (await createResp.json()) as { id: string };

  await page
    .getByRole("listitem")
    .filter({ hasText: "Quête par enfant" })
    .getByRole("link", { name: "Modifier" })
    .click();
  await page.waitForURL("**/quests/**");

  {
    const postResp = page.waitForResponse(
      (r) => r.request().method() === "POST" && r.url().includes("/challenges/"),
    );
    await page.getByRole("button", { name: "+ Clavier numérique" }).click();
    await postResp;
    await page.locator("#ch-display").fill("Combien font 2 + 2 ?");
    await page.locator("#ch-answer").fill("4");
    const patchResp = page.waitForResponse(
      (r) => r.request().method() === "PATCH" && r.url().includes("/challenges/"),
    );
    await page.getByRole("button", { name: "Enregistrer", exact: true }).click();
    await patchResp;
  }

  // 3. Publish for both children -> two distinct share links
  const publishRespPromise = page.waitForResponse(
    (r) => r.request().method() === "POST" && r.url().includes("/publish/"),
  );
  await page.getByRole("button", { name: "Publier" }).click();
  await page.getByLabel("Léa").check();
  await page.getByLabel("Tom").check();
  await page.getByRole("button", { name: "Publier la quête" }).click();
  const publishResp = await publishRespPromise;
  const publishData = (await publishResp.json()) as {
    share_links: { child_name: string; pin: string }[];
  };

  expect(publishData.share_links).toHaveLength(2);
  const linksByName = Object.fromEntries(publishData.share_links.map((l) => [l.child_name, l.pin]));
  expect(linksByName.Léa).toBeTruthy();
  expect(linksByName.Tom).toBeTruthy();
  expect(linksByName.Léa).not.toBe(linksByName.Tom);

  await expect(page.getByText("Quête publiée ! 🎉")).toBeVisible();
  await expect(page.getByText("Léa")).toBeVisible();
  await expect(page.getByText("Tom")).toBeVisible();
  await page.getByRole("button", { name: "Fermer" }).click();

  // 4. Each link greets the right child
  for (const name of ["Léa", "Tom"]) {
    const kidPage = await page.context().newPage();
    await kidPage.goto(`/play/${linksByName[name]}`);
    await expect(kidPage.getByText(`Bonjour, ${name} !`)).toBeVisible();
    await expect(kidPage.getByText("Combien font 2 + 2 ?")).toBeVisible();
    await kidPage.getByRole("button", { name: "4", exact: true }).click();
    await kidPage.getByRole("button", { name: "Valider" }).click();
    await expect(kidPage.getByText("Bravo !")).toBeVisible({ timeout: 5000 });
    await kidPage.close();
  }

  // 5. Report lists each child by name
  await page.getByRole("link", { name: "📊 Rapport" }).click();
  await page.waitForURL(`**/quests/${created.id}/report`);
  await expect(page.getByRole("heading", { name: "Notes par enfant" })).toBeVisible();
  await expect(page.getByText("Léa")).toBeVisible();
  await expect(page.getByText("Tom")).toBeVisible();
});
