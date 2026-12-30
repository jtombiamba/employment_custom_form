import { test, expect, type APIRequestContext, type Page } from "@playwright/test";

const API = "http://localhost:8000/api";
// Mirrors the backend `QUESTS_MAX_CHALLENGES` / frontend
// `VITE_MAX_CHALLENGES_PER_QUEST` defaults used by the running stack.
const LIMIT = 20;

async function registerAndLogin(request: APIRequestContext, email: string): Promise<string> {
  const register = await request.post(`${API}/auth/register/`, {
    data: {
      email,
      password: "password123",
      first_name: "Paul",
      last_name: "Parent",
    },
  });
  expect(register.ok()).toBeTruthy();

  const login = await request.post(`${API}/auth/login/`, {
    data: { email, password: "password123" },
  });
  expect(login.ok()).toBeTruthy();
  return (await login.json()).access;
}

async function createQuestWithChallenges(
  request: APIRequestContext,
  access: string,
  count: number,
): Promise<string> {
  const auth = { Authorization: `Bearer ${access}` };

  const questResp = await request.post(`${API}/quests/`, {
    headers: auth,
    data: { title: "Quête limite", target_grade: "CE1" },
  });
  expect(questResp.ok()).toBeTruthy();
  const quest = await questResp.json();

  const versionsResp = await request.get(`${API}/quests/${quest.id}/versions/`, {
    headers: auth,
  });
  expect(versionsResp.ok()).toBeTruthy();
  const versionId = (await versionsResp.json())[0].id;

  for (let index = 0; index < count; index++) {
    const challengeResp = await request.post(
      `${API}/quests/${quest.id}/versions/${versionId}/challenges/`,
      { headers: auth, data: { input_type: "number_pad" } },
    );
    expect(challengeResp.ok()).toBeTruthy();
  }

  return quest.id;
}

async function loginThroughUI(page: Page, email: string): Promise<void> {
  await page.goto("/auth");
  await page.locator("#login-email").fill(email);
  await page.locator("#login-password").fill("password123");
  await Promise.all([
    page.waitForURL("**/quests"),
    page.getByRole("button", { name: "Sign In" }).click(),
  ]);
}

test("backend rejects the 21st challenge and over-limit generation", async ({ request }) => {
  const email = `limit+${Date.now()}@example.com`;
  const access = await registerAndLogin(request, email);
  const auth = { Authorization: `Bearer ${access}` };

  const questId = await createQuestWithChallenges(request, access, LIMIT);

  const versionsResp = await request.get(`${API}/quests/${questId}/versions/`, {
    headers: auth,
  });
  const versionId = (await versionsResp.json())[0].id;

  const overflowResp = await request.post(
    `${API}/quests/${questId}/versions/${versionId}/challenges/`,
    { headers: auth, data: { input_type: "number_pad" } },
  );
  expect(overflowResp.status()).toBe(400);

  const generateResp = await request.post(`${API}/quests/generate/`, {
    headers: auth,
    data: { grade: "CE1", subject: "math", count: LIMIT + 1 },
  });
  expect(generateResp.status()).toBe(400);
});

test("builder disables challenge creation once the limit is reached", async ({ page, request }) => {
  const email = `freeze+${Date.now()}@example.com`;
  const access = await registerAndLogin(request, email);
  await createQuestWithChallenges(request, access, LIMIT);

  await loginThroughUI(page, email);
  await page
    .getByRole("listitem")
    .filter({ hasText: "Quête limite" })
    .getByRole("link", { name: "Modifier" })
    .click();
  await page.waitForURL("**/quests/**");

  await expect(page.getByRole("button", { name: "+ Clavier numérique" })).toBeDisabled();
  await expect(page.getByRole("button", { name: "Générer" })).toBeDisabled();
});
