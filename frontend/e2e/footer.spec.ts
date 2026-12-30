import { test, expect, Page } from "@playwright/test";

/**
 * Parent-view footer smoke tests (quests feature).
 *
 * Covers the three footer elements: "Conditions d'utilisation" (terms modal),
 * "Contactez-nous" (contact modal), and the runtime version. The version is
 * injected by overriding env-config.js, mirroring what env-config.sh does at
 * container startup.
 */

const APP_VERSION = "v9.9.9-test";

async function register(page: Page, email: string) {
  await page.goto("/auth");
  await page.getByRole("button", { name: "Don't have an account? Sign up" }).click();
  await page.locator("#reg-first-name").fill("Footer");
  await page.locator("#reg-last-name").fill("Tester");
  await page.locator("#reg-email").fill(email);
  await page.locator("#reg-password").fill("password123");
  await Promise.all([
    page.waitForURL("**/quests"),
    page.getByRole("button", { name: "Create Account" }).click(),
  ]);
}

test.describe("parent footer", () => {
  test("renders terms, contact and version in the footer", async ({ page }) => {
    await page.route("**/env-config.js", (route) =>
      route.fulfill({
        contentType: "application/javascript",
        body: `window.__RUNTIME_CONFIG__ = { API_BASE_URL: "/api", MEDIA_CDN_URL: "", NARRATION_TIMEOUT_MS: 3000, FEATURES: "quests", APP_VERSION: "${APP_VERSION}" };`,
      }),
    );

    await register(page, `footer+${Date.now()}@example.com`);

    const footer = page.locator("footer");
    await expect(footer.getByRole("button", { name: "Conditions d'utilisation" })).toBeVisible();
    await expect(footer.getByRole("button", { name: "Contactez-nous" })).toBeVisible();
    await expect(footer.getByText(`Version ${APP_VERSION}`)).toBeVisible();
  });

  test("opens the terms modal with AI, data and credit content", async ({ page }) => {
    await register(page, `footer-terms+${Date.now()}@example.com`);

    await page.getByRole("button", { name: "Conditions d'utilisation" }).click();

    const dialog = page.getByRole("dialog", { name: "Conditions d'utilisation" });
    await expect(dialog).toBeVisible();
    await expect(dialog.getByText("Qwen")).toBeVisible();
    await expect(dialog.getByText("Gemini")).toBeVisible();
    await expect(
      dialog.getByText("Reconnaissance d'écriture par intelligence artificielle"),
    ).toBeVisible();
    await expect(dialog.getByText("Clavier numérique / choix multiple")).toBeVisible();

    // The user-facing terms must never mention the mock provider.
    await expect(dialog.getByText(/mock/i)).toHaveCount(0);

    await dialog.getByLabel("Fermer").click();
    await expect(dialog).toHaveCount(0);
  });

  test("submits the contact form", async ({ page }) => {
    await register(page, `footer-contact+${Date.now()}@example.com`);

    await page.getByRole("button", { name: "Contactez-nous" }).click();

    const dialog = page.getByRole("dialog", { name: "Contactez-nous" });
    await expect(dialog).toBeVisible();

    await dialog.locator("#contact-name").fill("Parent Test");
    await dialog.locator("#contact-email").fill("parent@example.com");
    await dialog.locator("#contact-subject").fill("Question");
    await dialog.locator("#contact-message").fill("Bonjour");

    await dialog.getByRole("button", { name: "Envoyer" }).click();
    await expect(dialog.getByText("Message envoyé")).toBeVisible();
  });
});
