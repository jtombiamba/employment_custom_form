import { test, expect, Page } from "@playwright/test";

/**
 * Feature-flag deployment smoke tests.
 *
 * A single deployment exposes one VITE_FEATURES value ("all", "forms", or
 * "quests"). Run this suite against each variant by setting E2E_FEATURES to
 * match the deployed flag (defaults to "all"):
 *
 *   E2E_FEATURES=quests npm run test:e2e -- feature-flags
 *
 * The Playwright config records a video and screenshots for every test.
 */

type Mode = "all" | "forms" | "quests";

const mode: Mode = (process.env.E2E_FEATURES as Mode) || "all";

const EXPECTED = {
  all: {
    home: "/dashboard",
    appName: "Custom Form Builder",
    questsSwitchVisible: true,
    formsSwitchVisible: true,
  },
  forms: {
    home: "/dashboard",
    appName: "Custom Form Builder",
    questsSwitchVisible: false,
    formsSwitchVisible: true,
  },
  quests: {
    home: "/quests",
    appName: "Mes Quêtes d'Apprentissage",
    questsSwitchVisible: true,
    formsSwitchVisible: false,
  },
}[mode];

const ARTIFACTS = "test-results/screenshots";

async function shot(page: Page, name: string) {
  await page.screenshot({ path: `${ARTIFACTS}/${name}.png`, fullPage: true });
}

async function register(page: Page, email: string) {
  await page.goto("/auth");
  await page.getByRole("button", { name: "Don't have an account? Sign up" }).click();
  await page.locator("#reg-first-name").fill("Flag");
  await page.locator("#reg-last-name").fill("Tester");
  await page.locator("#reg-email").fill(email);
  await page.locator("#reg-password").fill("password123");
  await Promise.all([
    page.waitForURL(`**${EXPECTED.home}`),
    page.getByRole("button", { name: "Create Account" }).click(),
  ]);
}

test("lands on the enabled home with feature-aware branding", async ({ page }) => {
  await register(page, `flag+${Date.now()}@example.com`);

  await expect(page).toHaveURL(new RegExp(`${EXPECTED.home}$`));
  await expect(page).toHaveTitle(EXPECTED.appName);

  if (EXPECTED.home === "/dashboard") {
    await expect(page.getByRole("heading", { name: EXPECTED.appName, level: 1 })).toBeVisible();
    const questsSwitch = page.getByRole("link", { name: /Quêtes/ });
    if (EXPECTED.questsSwitchVisible) {
      await expect(questsSwitch).toBeVisible();
    } else {
      await expect(questsSwitch).toHaveCount(0);
    }
  } else {
    await expect(page.getByText("Mes Quêtes d'Apprentissage")).toBeVisible();
    const formsSwitch = page.getByRole("link", { name: "Formulaires" });
    if (EXPECTED.formsSwitchVisible) {
      await expect(formsSwitch).toBeVisible();
    } else {
      await expect(formsSwitch).toHaveCount(0);
    }
  }

  await shot(page, `feature-${mode}-home`);
});

test("redirects disabled-feature routes to the enabled home", async ({ page }) => {
  test.skip(mode === "all", "No feature is disabled in 'all' mode");
  await register(page, `flag-redirect+${Date.now()}@example.com`);

  if (mode === "quests") {
    await page.goto("/dashboard");
    await expect(page).toHaveURL(new RegExp(`${EXPECTED.home}$`));
    await page.goto("/forms/t/disabled-token");
    await expect(page).toHaveURL(new RegExp(`${EXPECTED.home}$`));
  } else {
    await page.goto("/quests");
    await expect(page).toHaveURL(new RegExp(`${EXPECTED.home}$`));
    await page.goto("/play/000000");
    await expect(page).toHaveURL(new RegExp(`${EXPECTED.home}$`));
  }
});
