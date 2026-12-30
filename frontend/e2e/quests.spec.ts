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

async function publishAndGetPin(page: Page, childName = "Léa"): Promise<string> {
  const publishResp = page.waitForResponse(
    (r) => r.request().method() === "POST" && r.url().includes("/publish/"),
  );
  await page.getByRole("button", { name: "Publier" }).click();
  await page.getByLabel("Ajouter un enfant").fill(childName);
  await page.getByRole("button", { name: "Ajouter", exact: true }).click();
  await page.getByLabel(childName).check();
  await page.getByRole("button", { name: "Publier la quête" }).click();
  const resp = await publishResp;
  const links = (await resp.json()).share_links as { pin: string }[];
  const pin = links[0].pin;
  expect(pin).toBeTruthy();
  await page.getByRole("button", { name: "Fermer" }).click();
  return pin;
}

test("parent creates a quest and sees it listed", async ({ page }) => {
  const runId = Date.now();
  const email = `parent+${runId}@example.com`;

  await register(page, email);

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

test("child plays a quest by PIN and earns points", async ({ page }) => {
  const runId = Date.now();
  const email = `play+${runId}@example.com`;

  await register(page, email);

  await page.locator("#quest-title").fill("Aventure à jouer");
  await page.locator("#quest-grade").selectOption("CP");
  const createResp = page.waitForResponse(
    (r) => r.request().method() === "POST" && r.url().includes("/quests/"),
  );
  await page.getByRole("button", { name: "Créer la quête" }).click();
  await createResp;

  await page
    .getByRole("listitem")
    .filter({ hasText: "Aventure à jouer" })
    .getByRole("link", { name: "Modifier" })
    .click();
  await page.waitForURL("**/quests/**");

  // Add a multiple-choice challenge (correct answer = "Pluie")
  {
    const postResp = page.waitForResponse(
      (r) => r.request().method() === "POST" && r.url().includes("/challenges/"),
    );
    await page.getByRole("button", { name: "+ Choix multiple" }).click();
    await postResp;

    await page.locator("#ch-display").fill("Quel temps fait-il quand on a un parapluie ?");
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

  // Add a number-pad challenge (correct answer = 8)
  {
    const postResp = page.waitForResponse(
      (r) => r.request().method() === "POST" && r.url().includes("/challenges/"),
    );
    await page.getByRole("button", { name: "+ Clavier numérique" }).click();
    await postResp;

    await page.locator("#ch-display").fill("Combien font 5 + 3 ?");
    await page.locator("#ch-answer").fill("8");

    const patchResp = page.waitForResponse(
      (r) => r.request().method() === "PATCH" && r.url().includes("/challenges/"),
    );
    await page.getByRole("button", { name: "Enregistrer", exact: true }).click();
    await patchResp;
  }

  const pin = await publishAndGetPin(page);

  // Play the quest
  const kidPage = await page.context().newPage();
  await kidPage.goto(`/play/${pin}`);

  await expect(kidPage.getByText("Quel temps fait-il quand on a un parapluie ?")).toBeVisible();

  await kidPage.getByRole("button", { name: "Pluie" }).click();
  await kidPage.getByRole("button", { name: "Valider" }).click();

  await expect(kidPage.getByText("Combien font 5 + 3 ?")).toBeVisible({
    timeout: 5000,
  });

  await kidPage.getByRole("button", { name: "8", exact: true }).click();
  await kidPage.getByRole("button", { name: "Valider" }).click();

  await expect(kidPage.getByText("Bravo !")).toBeVisible({ timeout: 5000 });
  await expect(kidPage.getByText("30 / 30")).toBeVisible();
});

test("child draws on the handwriting pad and gets recognition", async ({ page }) => {
  const runId = Date.now();
  const email = `write+${runId}@example.com`;

  await register(page, email);

  await page.locator("#quest-title").fill("Ardoise magique");
  const createResp = page.waitForResponse(
    (r) => r.request().method() === "POST" && r.url().includes("/quests/"),
  );
  await page.getByRole("button", { name: "Créer la quête" }).click();
  await createResp;

  await page
    .getByRole("listitem")
    .filter({ hasText: "Ardoise magique" })
    .getByRole("link", { name: "Modifier" })
    .click();
  await page.waitForURL("**/quests/**");

  {
    const postResp = page.waitForResponse(
      (r) => r.request().method() === "POST" && r.url().includes("/challenges/"),
    );
    await page.getByRole("button", { name: "+ Ardoise d'écriture" }).click();
    await postResp;

    await page.locator("#ch-display").fill("Écris le nombre 8");
    await page.locator("#ch-answer").fill("8");

    const patchResp = page.waitForResponse(
      (r) => r.request().method() === "PATCH" && r.url().includes("/challenges/"),
    );
    await page.getByRole("button", { name: "Enregistrer", exact: true }).click();
    await patchResp;
  }

  // Add a number-pad challenge so the handwriting challenge is not last
  {
    const postResp = page.waitForResponse(
      (r) => r.request().method() === "POST" && r.url().includes("/challenges/"),
    );
    await page.getByRole("button", { name: "+ Clavier numérique" }).click();
    await postResp;

    await page.locator("#ch-display").fill("Combien font 4 + 4 ?");
    await page.locator("#ch-answer").fill("8");

    const patchResp = page.waitForResponse(
      (r) => r.request().method() === "PATCH" && r.url().includes("/challenges/"),
    );
    await page.getByRole("button", { name: "Enregistrer", exact: true }).click();
    await patchResp;
  }

  const pin = await publishAndGetPin(page);

  const kidPage = await page.context().newPage();
  await kidPage.goto(`/play/${pin}`);
  await expect(kidPage.getByText("Écris le nombre 8")).toBeVisible();

  const pad = kidPage.getByTestId("handwriting-pad");
  await expect(pad).toBeVisible();
  const box = (await pad.boundingBox())!;
  await kidPage.mouse.move(box.x + 20, box.y + 20);
  await kidPage.mouse.down();
  await kidPage.mouse.move(box.x + 80, box.y + 40, { steps: 10 });
  await kidPage.mouse.move(box.x + 120, box.y + 20, { steps: 10 });
  await kidPage.mouse.up();

  await kidPage.getByRole("button", { name: "Envoyer" }).click();

  await expect(kidPage.getByText("J'ai lu : « 8 »")).toBeVisible({ timeout: 5000 });

  await expect(kidPage.getByText("Combien font 4 + 4 ?")).toBeVisible({ timeout: 5000 });
  await kidPage.getByRole("button", { name: "8", exact: true }).click();
  await kidPage.getByRole("button", { name: "Valider" }).click();
  await expect(kidPage.getByText("Bravo !")).toBeVisible({ timeout: 5000 });
});

test("parent publishes a quest and shares a PIN link", async ({ page }) => {
  const runId = Date.now();
  const email = `publish+${runId}@example.com`;

  await register(page, email);

  await page.locator("#quest-title").fill("Quête à publier");
  const createResp = page.waitForResponse(
    (r) => r.request().method() === "POST" && r.url().includes("/quests/"),
  );
  await page.getByRole("button", { name: "Créer la quête" }).click();
  await createResp;

  await page
    .getByRole("listitem")
    .filter({ hasText: "Quête à publier" })
    .getByRole("link", { name: "Modifier" })
    .click();
  await page.waitForURL("**/quests/**");

  // Add one challenge so the quest can be published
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

  // Publish: select a child to mint a per-child link
  const publishResp = page.waitForResponse(
    (r) => r.request().method() === "POST" && r.url().includes("/publish/"),
  );
  await page.getByRole("button", { name: "Publier" }).click();
  await page.getByLabel("Ajouter un enfant").fill("Léa");
  await page.getByRole("button", { name: "Ajouter", exact: true }).click();
  await page.getByLabel("Léa").check();
  await page.getByRole("button", { name: "Publier la quête" }).click();
  await publishResp;

  await expect(page.getByText("Quête publiée ! 🎉")).toBeVisible();
  await expect(page.getByText("Léa")).toBeVisible();
  const pinText = page.locator("text=/^\\d{6}$/");
  await expect(pinText).toBeVisible();

  await page.getByRole("button", { name: "Fermer" }).click();
  await expect(page.getByText(/Version 1/)).toBeVisible();
  await expect(page.getByRole("button", { name: "+ Nouvelle version" })).toBeVisible();
});

test("parent views the mastery report after a child plays", async ({ page }) => {
  const runId = Date.now();
  const email = `report+${runId}@example.com`;

  await register(page, email);

  await page.locator("#quest-title").fill("Quête à rapporter");
  const createRespPromise = page.waitForResponse(
    (r) => r.request().method() === "POST" && r.url().includes("/quests/"),
  );
  await page.getByRole("button", { name: "Créer la quête" }).click();
  const createResp = await createRespPromise;
  const { id: questId } = (await createResp.json()) as { id: string };

  await page
    .getByRole("listitem")
    .filter({ hasText: "Quête à rapporter" })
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

  const pin = await publishAndGetPin(page);

  // Child plays: one wrong answer, then a correct answer
  const kidPage = await page.context().newPage();
  await kidPage.goto(`/play/${pin}`);
  await expect(kidPage.getByText("Combien font 4 + 4 ?")).toBeVisible();

  await kidPage.getByRole("button", { name: "5", exact: true }).click();
  await kidPage.getByRole("button", { name: "Valider" }).click();
  await expect(kidPage.getByText("Pas tout à fait, réessaie ! 💪")).toBeVisible();

  await kidPage.getByRole("button", { name: "8", exact: true }).click();
  await kidPage.getByRole("button", { name: "Valider" }).click();
  await expect(kidPage.getByText("Bravo !")).toBeVisible({ timeout: 5000 });

  // Parent views the report (SPA navigation to keep auth session)
  await page.getByRole("link", { name: "📊 Rapport" }).click();
  await page.waitForURL(`**/quests/${questId}/report`);
  await expect(page.getByText(/Rapport : Quête à rapporter/)).toBeVisible();
  await expect(page.getByText("Parties terminées")).toBeVisible();
  await expect(page.getByText("1/2 bonnes")).toBeVisible();
  await expect(page.getByText("1 à refaire")).toBeVisible();
});

test("mascot celebrates with a star burst and mute persists", async ({ page }) => {
  const runId = Date.now();
  const email = `polish+${runId}@example.com`;

  await register(page, email);

  await page.locator("#quest-title").fill("Fête des étoiles");
  const createResp = page.waitForResponse(
    (r) => r.request().method() === "POST" && r.url().includes("/quests/"),
  );
  await page.getByRole("button", { name: "Créer la quête" }).click();
  await createResp;

  await page
    .getByRole("listitem")
    .filter({ hasText: "Fête des étoiles" })
    .getByRole("link", { name: "Modifier" })
    .click();
  await page.waitForURL("**/quests/**");

  const addNumberChallenge = async (text: string, answer: string) => {
    const postResp = page.waitForResponse(
      (r) => r.request().method() === "POST" && r.url().includes("/challenges/"),
    );
    await page.getByRole("button", { name: "+ Clavier numérique" }).click();
    await postResp;
    await page.locator("#ch-display").fill(text);
    await page.locator("#ch-answer").fill(answer);
    const patchResp = page.waitForResponse(
      (r) => r.request().method() === "PATCH" && r.url().includes("/challenges/"),
    );
    await page.getByRole("button", { name: "Enregistrer", exact: true }).click();
    await patchResp;
  };

  await addNumberChallenge("Combien font 2 + 2 ?", "4");
  await addNumberChallenge("Combien font 3 + 3 ?", "6");

  const pin = await publishAndGetPin(page);

  const kidPage = await page.context().newPage();
  await kidPage.goto(`/play/${pin}`);
  await expect(kidPage.getByText("Combien font 2 + 2 ?")).toBeVisible();

  // Mute toggle changes state
  const muteButton = kidPage.getByRole("button", { name: "Couper le son" });
  await muteButton.click();
  await expect(kidPage.getByRole("button", { name: "Activer le son" })).toBeVisible();

  // Correct answer triggers star burst celebration
  await kidPage.getByRole("button", { name: "4", exact: true }).click();
  await kidPage.getByRole("button", { name: "Valider" }).click();
  await expect(kidPage.getByTestId("star-burst")).toBeVisible();
  await expect(kidPage.getByText("🌟 Bravo ! 🌟")).toBeVisible();

  // Finish the quest
  await expect(kidPage.getByText("Combien font 3 + 3 ?")).toBeVisible({ timeout: 5000 });
  await kidPage.getByRole("button", { name: "6", exact: true }).click();
  await kidPage.getByRole("button", { name: "Valider" }).click();
  await expect(kidPage.getByText("Bravo !")).toBeVisible({ timeout: 5000 });
});

test("parent generates quest challenges with the magic builder", async ({ page }) => {
  const runId = Date.now();
  const email = `magic+${runId}@example.com`;

  await register(page, email);

  await page.locator("#quest-title").fill("Génération magique");
  await page.locator("#quest-grade").selectOption("CE2");
  const createResp = page.waitForResponse(
    (r) => r.request().method() === "POST" && r.url().includes("/quests/"),
  );
  await page.getByRole("button", { name: "Créer la quête" }).click();
  await createResp;

  await page
    .getByRole("listitem")
    .filter({ hasText: "Génération magique" })
    .getByRole("link", { name: "Modifier" })
    .click();
  await page.waitForURL("**/quests/**");

  await expect(page.getByRole("heading", { name: "Génération magique" })).toBeVisible();

  await page.locator("#magic-subject").selectOption("math");
  await page.locator("#magic-count").selectOption("8");

  const generateResp = page.waitForResponse(
    (r) => r.request().method() === "POST" && r.url().includes("/quests/generate/"),
  );
  await page.getByRole("button", { name: "Générer", exact: true }).click();
  await generateResp;

  await expect(page.getByText("8 défis ajoutés !")).toBeVisible();

  const cards = page.getByRole("listitem").filter({ hasText: "Clavier numérique" });
  await expect(cards).toHaveCount(8);
});

test("child types a decimal answer on the number pad for a higher grade", async ({ page }) => {
  const runId = Date.now();
  const email = `decimal+${runId}@example.com`;

  await register(page, email);

  await page.locator("#quest-title").fill("Décimaux");
  await page.locator("#quest-grade").selectOption("CM1");
  const createResp = page.waitForResponse(
    (r) => r.request().method() === "POST" && r.url().includes("/quests/"),
  );
  await page.getByRole("button", { name: "Créer la quête" }).click();
  await createResp;

  await page
    .getByRole("listitem")
    .filter({ hasText: "Décimaux" })
    .getByRole("link", { name: "Modifier" })
    .click();
  await page.waitForURL("**/quests/**");

  {
    const postResp = page.waitForResponse(
      (r) => r.request().method() === "POST" && r.url().includes("/challenges/"),
    );
    await page.getByRole("button", { name: "+ Clavier numérique" }).click();
    await postResp;
    await page.locator("#ch-display").fill("Combien font 5 divisé par 2 ?");
    await page.locator("#ch-answer").fill("2,5");
    const patchResp = page.waitForResponse(
      (r) => r.request().method() === "PATCH" && r.url().includes("/challenges/"),
    );
    await page.getByRole("button", { name: "Enregistrer", exact: true }).click();
    await patchResp;
  }

  const pin = await publishAndGetPin(page);

  const kidPage = await page.context().newPage();
  await kidPage.goto(`/play/${pin}`);
  await expect(kidPage.getByText("Combien font 5 divisé par 2 ?")).toBeVisible();

  await kidPage.getByRole("button", { name: "2", exact: true }).click();
  await kidPage.getByRole("button", { name: "Virgule décimale" }).click();
  await kidPage.getByRole("button", { name: "5", exact: true }).click();
  await kidPage.getByRole("button", { name: "Valider" }).click();

  await expect(kidPage.getByText("Bravo !")).toBeVisible({ timeout: 5000 });
});

test("number pad hides the decimal delimiter for lower grades", async ({ page }) => {
  const runId = Date.now();
  const email = `integer+${runId}@example.com`;

  await register(page, email);

  await page.locator("#quest-title").fill("Entiers");
  await page.locator("#quest-grade").selectOption("CP");
  const createResp = page.waitForResponse(
    (r) => r.request().method() === "POST" && r.url().includes("/quests/"),
  );
  await page.getByRole("button", { name: "Créer la quête" }).click();
  await createResp;

  await page
    .getByRole("listitem")
    .filter({ hasText: "Entiers" })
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

  const pin = await publishAndGetPin(page);

  const kidPage = await page.context().newPage();
  await kidPage.goto(`/play/${pin}`);
  await expect(kidPage.getByText("Combien font 2 + 2 ?")).toBeVisible();

  await expect(kidPage.getByRole("button", { name: "Virgule décimale" })).toHaveCount(0);
  await kidPage.getByRole("button", { name: "4", exact: true }).click();
  await kidPage.getByRole("button", { name: "Valider" }).click();
  await expect(kidPage.getByText("Bravo !")).toBeVisible({ timeout: 5000 });
});
