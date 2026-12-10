import { defineConfig, devices } from "@playwright/test";

/**
 * E2E test configuration.
 *
 * Expects the full stack to already be running via:
 *   docker compose up --build
 *
 *   Frontend:  http://localhost:3000
 *   Backend:   http://localhost:8000/api
 *   MailHog:   http://localhost:8025
 */
export default defineConfig({
  testDir: "./e2e",
  fullyParallel: false,
  workers: 1,
  timeout: 60_000,
  expect: { timeout: 10_000 },

  reporter: [
    ["list"],
    ["html", { open: "never", outputFolder: "playwright-report" }],
  ],

  outputDir: "test-results",

  use: {
    baseURL: "http://localhost:3000",
    trace: "retain-on-failure",
    screenshot: "on",
    video: "on",
  },

  projects: [
    {
      name: "chromium",
      use: { ...devices["Desktop Chrome"] },
    },
  ],
});
