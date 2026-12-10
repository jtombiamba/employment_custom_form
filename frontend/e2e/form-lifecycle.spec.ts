import { test, expect, Page } from "@playwright/test";
import { getMagicToken } from "./helpers/mailhog";

/**
 * End-to-end lifecycle test:
 *   1. A manager registers and creates a questionnaire.
 *   2. The manager adds questions, validates, and sends the form.
 *   3. The interviewee opens the magic link and answers the questionnaire.
 *   4. The manager (and interviewee) retrieve the submitted answers.
 */

const ARTIFACTS = "test-results/screenshots";

async function shot(page: Page, name: string) {
  await page.screenshot({ path: `${ARTIFACTS}/${name}.png`, fullPage: true });
}

test("create a questionnaire, answer it, and retrieve the answers", async ({
  page,
}) => {
  const runId = Date.now();
  const managerEmail = `manager+${runId}@example.com`;
  const intervieweeEmail = `interviewee+${runId}@example.com`;
  const password = "password123";

  // ---------------------------------------------------------------------
  // 1. Manager registers (auto-login)
  // ---------------------------------------------------------------------
  await page.goto("/auth");
  await page.getByRole("button", { name: "Don't have an account? Sign up" }).click();

  await page.locator("#reg-first-name").fill("Ada");
  await page.locator("#reg-last-name").fill("Lovelace");
  await page.locator("#reg-email").fill(managerEmail);
  await page.locator("#reg-password").fill(password);

  await Promise.all([
    page.waitForURL("**/dashboard"),
    page.getByRole("button", { name: "Create Account" }).click(),
  ]);

  await expect(page.getByText("My Forms")).toBeVisible();

  // ---------------------------------------------------------------------
  // 2. Manager creates a new form
  // ---------------------------------------------------------------------
  await page.getByRole("button", { name: "+ Create New Form" }).click();
  await page.locator("#form-title").fill("Onboarding Questionnaire");
  await page.locator("#form-desc").fill("Collect new hire information");

  const listRespPromise = page.waitForResponse(
    (r) =>
      r.request().method() === "GET" && /\/api\/forms\/\??$/.test(new URL(r.url()).pathname),
  );
  await page.getByRole("button", { name: "Create Form" }).click();
  const listResp = await listRespPromise;
  const listData = (await listResp.json()) as Array<{ id: string; title: string }>;
  const created = listData.find((f) => f.title === "Onboarding Questionnaire");
  const formId = created!.id;

  await expect(
    page.getByRole("heading", { name: "Onboarding Questionnaire" }),
  ).toBeVisible();
  await shot(page, "01-dashboard-form-created");

  // ---------------------------------------------------------------------
  // 3. Open the builder (auto-creates a draft version)
  // ---------------------------------------------------------------------
  await page.getByRole("button", { name: "Edit" }).click();
  await page.waitForURL(`**/forms/${formId}`);
  await expect(page.getByText("Add Question")).toBeVisible();
  await expect(page.getByText("No questions yet.")).toBeVisible();

  // ---------------------------------------------------------------------
  // 4. Add a required short-text question
  // ---------------------------------------------------------------------
  {
    const createResp = page.waitForResponse(
      (r) => r.request().method() === "POST" && r.url().includes("/questions/"),
    );
    await page.getByRole("button", { name: "Short Text" }).click();
    await createResp;
    await page.waitForTimeout(300);

    await page.locator("#q-title").fill("What is your name?");
    await page.locator("#q-required").check();

    const patchResp = page.waitForResponse(
      (r) => r.request().method() === "PATCH" && r.url().includes("/questions/"),
    );
    await page.getByRole("button", { name: "Save Changes" }).click();
    await patchResp;
  }

  // ---------------------------------------------------------------------
  // 5. Add a single-choice question with two options
  // ---------------------------------------------------------------------
  {
    const createResp = page.waitForResponse(
      (r) => r.request().method() === "POST" && r.url().includes("/questions/"),
    );
    await page.getByRole("button", { name: "Single Choice" }).click();
    await createResp;
    await page.waitForTimeout(300);

    await page.locator("#q-title").fill("Do you agree to the terms?");

    await page.getByRole("button", { name: "+ Add" }).click();
    await page.getByRole("button", { name: "+ Add" }).click();

    await page.getByPlaceholder("Label").nth(0).fill("Yes");
    await page.getByPlaceholder("Value").nth(0).fill("yes");
    await page.getByPlaceholder("Label").nth(1).fill("No");
    await page.getByPlaceholder("Value").nth(1).fill("no");

    const patchResp = page.waitForResponse(
      (r) => r.request().method() === "PATCH" && r.url().includes("/questions/"),
    );
    await page.getByRole("button", { name: "Save Changes" }).click();
    await patchResp;
  }

  await shot(page, "02-builder-questions-added");

  // ---------------------------------------------------------------------
  // 6. Validate (freeze) the version
  // ---------------------------------------------------------------------
  const validateRespPromise = page.waitForResponse(
    (r) => r.request().method() === "POST" && r.url().includes("/validate/"),
  );
  await page.getByRole("button", { name: "Validate" }).click();
  await validateRespPromise;

  await expect(page.getByText("validated", { exact: true })).toBeVisible();
  await shot(page, "03-builder-validated");

  // ---------------------------------------------------------------------
  // 7. Send the form to the interviewee
  // ---------------------------------------------------------------------
  await page.getByRole("button", { name: "Send" }).click();
  await page.locator("#send-emails").fill(intervieweeEmail);
  await shot(page, "04-send-modal");

  const sendRespPromise = page.waitForResponse(
    (r) => r.request().method() === "POST" && r.url().includes("/send/"),
  );
  await page
    .locator("form", { has: page.locator("#send-emails") })
    .getByRole("button", { name: "Send", exact: true })
    .click();
  await sendRespPromise;

  // ---------------------------------------------------------------------
  // 8. Interviewee opens the magic link (token read from MailHog)
  // ---------------------------------------------------------------------
  const token = await getMagicToken(intervieweeEmail);

  const context = page.context();
  const intervieweePage = await context.newPage();
  await intervieweePage.goto(`/forms/t/${token}`);

  await expect(
    intervieweePage.getByRole("heading", { name: "Onboarding Questionnaire" }),
  ).toBeVisible();

  await intervieweePage
    .getByPlaceholder("Your answer")
    .first()
    .fill("Jane Doe");
  await intervieweePage.getByLabel("Yes").check();
  await shot(intervieweePage, "05-interviewee-filled");

  await intervieweePage
    .getByRole("button", { name: "Submit Response" })
    .click();

  await expect(intervieweePage.getByText("Thank You!")).toBeVisible();
  await expect(intervieweePage.getByText("Jane Doe")).toBeVisible();
  await expect(intervieweePage.getByText("yes")).toBeVisible();
  await shot(intervieweePage, "06-interviewee-submitted");

  // ---------------------------------------------------------------------
  // 9. Manager retrieves the answers (via the builder's "Responses" button)
  // ---------------------------------------------------------------------
  await page.getByRole("button", { name: "Responses" }).click();
  await page.waitForURL(`**/versions/*/responses`);

  await expect(page.getByText(intervieweeEmail)).toBeVisible();
  await shot(page, "07-manager-responses-list");

  await page.getByRole("button", { name: "View" }).click();
  await page.waitForURL(`**/responses/*`);

  await expect(page.getByText("Response Detail")).toBeVisible();
  await expect(page.getByText("Jane Doe")).toBeVisible();
  await expect(page.getByText("yes")).toBeVisible();
  await shot(page, "08-manager-response-detail");
});
