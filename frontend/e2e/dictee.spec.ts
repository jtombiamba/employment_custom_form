import { test, expect, Page } from "@playwright/test";

declare global {
  interface Window {
    __spoken: string[];
  }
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

async function publishAndGetPin(page: Page): Promise<string> {
  const publishResp = page.waitForResponse(
    (r) => r.request().method() === "POST" && r.url().includes("/publish/"),
  );
  await page.getByRole("button", { name: "Publier" }).click();
  const resp = await publishResp;
  const pin = (await resp.json()).share_pin as string;
  expect(pin).toBeTruthy();
  await page.getByRole("button", { name: "Fermer" }).click();
  return pin;
}

test("dictée plays audio only and shows one letter box per character", async ({ page }) => {
  const runId = Date.now();
  const email = `dictee+${runId}@example.com`;

  await register(page, email);

  await page.getByRole("link", { name: /Quêtes/ }).click();
  await page.waitForURL("**/quests");

  await page.locator("#quest-title").fill("Dictée de la pomme");
  await page.locator("#quest-grade").selectOption("CP");
  await page.locator("#quest-subject").selectOption("reading");
  const createResp = page.waitForResponse(
    (r) => r.request().method() === "POST" && r.url().includes("/quests/"),
  );
  await page.getByRole("button", { name: "Créer la quête" }).click();
  await createResp;

  await page
    .getByRole("listitem")
    .filter({ hasText: "Dictée de la pomme" })
    .getByRole("link", { name: "Modifier" })
    .click();
  await page.waitForURL("**/quests/**");

  // --- Add a dictée challenge with letter boxes enabled ---
  {
    const postResp = page.waitForResponse(
      (r) => r.request().method() === "POST" && r.url().includes("/challenges/"),
    );
    await page.getByRole("button", { name: "+ Dictée" }).click();
    await postResp;

    await page.locator("#ch-dictee-text").fill("la pomme");
    await page.locator("#ch-answer").fill("la pomme");
    const checkbox = page.getByRole("checkbox");
    await checkbox.check();
    await expect(checkbox).toBeChecked();

    const patchResp = page.waitForResponse(
      (r) => r.request().method() === "PATCH" && r.url().includes("/challenges/"),
    );
    await page.getByRole("button", { name: "Enregistrer", exact: true }).click();
    await patchResp;
  }

  // --- Add a number-pad challenge so the dictée is not the last question ---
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

  // --- Child plays: the dictated text must only be spoken, never displayed ---
  const kidPage = await page.context().newPage();
  await kidPage.addInitScript(() => {
    window.__spoken = [];
    const synth = window.speechSynthesis;
    synth.speak = (utterance) => {
      window.__spoken.push(utterance.text);
    };
    synth.cancel = () => {};
  });

  await kidPage.goto(`/play/${pin}`);

  // The dictated text is not rendered anywhere on screen (audio only).
  await expect(kidPage.getByText("la pomme", { exact: true })).toHaveCount(0);
  // ...but it is narrated aloud.
  await kidPage.waitForFunction((expected) => window.__spoken.includes(expected), "la pomme");

  // One letter box per non-space character: "la pomme" -> 7 boxes.
  const boxes = kidPage.getByTestId("letter-box");
  await expect(boxes).toHaveCount(7);

  // Boxes must be wide/tall enough for a child to write in.
  const firstBox = (await boxes.first().boundingBox())!;
  expect(firstBox.width).toBeGreaterThanOrEqual(28);
  expect(firstBox.height).toBeGreaterThanOrEqual(32);

  // Capture a screenshot of the letter-box scaffold for the report.
  await kidPage.screenshot({ path: "test-results/dictee-letter-boxes.png" });

  // Draw on the handwriting pad and submit.
  const pad = kidPage.getByTestId("handwriting-pad");
  await expect(pad).toBeVisible();
  const box = (await pad.boundingBox())!;
  await kidPage.mouse.move(box.x + 20, box.y + 20);
  await kidPage.mouse.down();
  await kidPage.mouse.move(box.x + 80, box.y + 40, { steps: 10 });
  await kidPage.mouse.move(box.x + 140, box.y + 20, { steps: 10 });
  await kidPage.mouse.up();

  await kidPage.getByRole("button", { name: "Envoyer" }).click();

  await expect(kidPage.getByText("J'ai lu : « la pomme »")).toBeVisible({ timeout: 5000 });

  await expect(kidPage.getByText("Combien font 2 + 2 ?")).toBeVisible({ timeout: 5000 });
  await kidPage.getByRole("button", { name: "4", exact: true }).click();
  await kidPage.getByRole("button", { name: "Valider" }).click();
  await expect(kidPage.getByText("Bravo !")).toBeVisible({ timeout: 5000 });
});
