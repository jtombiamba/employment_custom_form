import { test, expect, type APIRequestContext } from "@playwright/test";

const API = "http://localhost:8000/api";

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

/**
 * Verifies the per-parent usage summary aggregates the owner's AI calls:
 * generating a quest records a ``text`` usage row attributed to the owner,
 * which the usage endpoint then reports alongside the credits spent.
 */
test("parent usage summary reports token usage per capability", async ({ request }) => {
  const email = `usage-dashboard+${Date.now()}@example.com`;
  const access = await registerAndLogin(request, email);
  const auth = { Authorization: `Bearer ${access}` };

  const empty = await request.get(`${API}/quests/usage/`, { headers: auth });
  expect(empty.ok()).toBeTruthy();
  expect((await empty.json()).credits_spent).toBe(0);

  const genResp = await request.post(`${API}/quests/generate/`, {
    headers: auth,
    data: { grade: "CE1", subject: "math", count: 2 },
  });
  expect(genResp.ok()).toBeTruthy();

  const usageResp = await request.get(`${API}/quests/usage/`, { headers: auth });
  expect(usageResp.ok()).toBeTruthy();
  const usage = await usageResp.json();

  expect(usage.credits_spent).toBeGreaterThanOrEqual(1);
  expect(usage.totals.text.calls).toBe(1);
  expect(usage.recent[0].capability).toBe("text");
});
