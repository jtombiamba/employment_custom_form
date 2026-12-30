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

interface GenerateResponse {
  challenges: unknown[];
  usage: {
    prompt_tokens: number;
    completion_tokens: number;
    total_tokens: number;
  };
  cost: number;
}

/**
 * Verifies that every generation call reports consistent token usage and bills
 * the owner ``ceil(total_tokens / 500)`` credits (min 1), and that the credit
 * balance decreases by the sum of each call's cost across multiple calls.
 *
 * Runs with either the mock or a real (RAG-enabled) provider: with mock the
 * usage is 0 tokens (flat 1 credit per call); with a real provider the
 * retrieved curriculum context inflates ``prompt_tokens`` and the cost follows.
 */
test("generation token usage and credit evolution are consistent per call", async ({ request }) => {
  const email = `rag+${Date.now()}@example.com`;
  const access = await registerAndLogin(request, email);
  const auth = { Authorization: `Bearer ${access}` };

  const currentCredits = async (): Promise<number> => {
    const me = await request.get(`${API}/auth/me/`, { headers: auth });
    expect(me.ok()).toBeTruthy();
    return (await me.json()).credits;
  };

  const creditsBefore = await currentCredits();

  const calls = [
    { grade: "CE1", subject: "math", topic: "additions", count: 1 },
    { grade: "CE1", subject: "reading", topic: "compréhension", count: 2 },
    { grade: "CM2", subject: "math", topic: "fractions", count: 3 },
  ];

  let totalCost = 0;
  for (const payload of calls) {
    const response = await request.post(`${API}/quests/generate/`, {
      headers: auth,
      data: payload,
    });
    expect(response.ok()).toBeTruthy();
    const body = (await response.json()) as GenerateResponse;

    // Token accounting is internally consistent.
    expect(body.usage.total_tokens).toBe(body.usage.prompt_tokens + body.usage.completion_tokens);
    // Cost is derived from total tokens, minimum one credit.
    const expectedCost = Math.max(1, Math.ceil(body.usage.total_tokens / 500));
    expect(body.cost).toBe(expectedCost);

    totalCost += body.cost;
    // Credits drop by exactly this call's cost.
    expect(await currentCredits()).toBe(creditsBefore - totalCost);
  }
});
