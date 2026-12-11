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

test("every question is read aloud via speech synthesis", async ({ page }) => {
  const runId = Date.now();
  const email = `narration+${runId}@example.com`;

  await register(page, email);

  await page.getByRole("link", { name: /Quêtes/ }).click();
  await page.waitForURL("**/quests");

  await page.locator("#quest-title").fill("Quête à voix haute");
  await page.locator("#quest-grade").selectOption("CP");
  const createRespPromise = page.waitForResponse(
    (r) => r.request().method() === "POST" && r.url().includes("/quests/"),
  );
  await page.getByRole("button", { name: "Créer la quête" }).click();
  const createResp = await createRespPromise;
  const pin = (await createResp.json()).share_pin as string;
  expect(pin).toBeTruthy();

  await page
    .getByRole("listitem")
    .filter({ hasText: "Quête à voix haute" })
    .getByRole("link", { name: "Modifier" })
    .click();
  await page.waitForURL("**/quests/**");

  const addChallenge = async (spoken: string, answer: string) => {
    const postResp = page.waitForResponse(
      (r) => r.request().method() === "POST" && r.url().includes("/challenges/"),
    );
    await page.getByRole("button", { name: "+ Clavier numérique" }).click();
    await postResp;
    await page.locator("#ch-display").fill(spoken);
    await page.locator("#ch-spoken").fill(spoken);
    await page.locator("#ch-answer").fill(answer);
    const patchResp = page.waitForResponse(
      (r) => r.request().method() === "PATCH" && r.url().includes("/challenges/"),
    );
    await page.getByRole("button", { name: "Enregistrer", exact: true }).click();
    await patchResp;
  };

  const questions = [
    { spoken: "Combien font deux plus deux ?", answer: "4" },
    { spoken: "Combien font trois plus trois ?", answer: "6" },
    { spoken: "Combien font quatre plus quatre ?", answer: "8" },
  ];
  for (const question of questions) {
    await addChallenge(question.spoken, question.answer);
  }

  // Publishing triggers the backend TTS pipeline; in mock mode it must leave
  // audio_url empty so the player falls back to browser speech synthesis.
  const publishResp = page.waitForResponse(
    (r) => r.request().method() === "POST" && r.url().includes("/publish/"),
  );
  await page.getByRole("button", { name: "Publier" }).click();
  await publishResp;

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

  // Each question is auto-read on display; verify all three are narrated.
  for (const question of questions) {
    await expect(kidPage.getByText(question.spoken)).toBeVisible();
    await kidPage.waitForFunction(
      (expected) => window.__spoken.includes(expected),
      question.spoken,
    );

    await kidPage.getByRole("button", { name: question.answer, exact: true }).click();
    await kidPage.getByRole("button", { name: "Valider" }).click();
  }

  await expect(kidPage.getByText("Bravo !")).toBeVisible({ timeout: 5000 });
});
