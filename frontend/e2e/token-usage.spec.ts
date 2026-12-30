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
 * Requires a real (non-mock) AI provider — set ``AI_MOCK=False`` in the backend
 * env — so generation and TTS return real token usage and bill the owner.
 *
 * Verifies that every paid call keeps token usage and credit consumption in
 * sync: generation charges ``ceil(tokens/500)`` (min 1), quest creation is a
 * flat 1 credit, and publishing charges the TTS tokens recorded per challenge.
 */
test("token usage and credit evolution are tracked per call", async ({ request }) => {
  const email = `usage+${Date.now()}@example.com`;
  const access = await registerAndLogin(request, email);
  const auth = { Authorization: `Bearer ${access}` };

  const currentCredits = async (): Promise<number> => {
    const me = await request.get(`${API}/auth/me/`, { headers: auth });
    expect(me.ok()).toBeTruthy();
    return (await me.json()).credits;
  };

  const creditsBefore = await currentCredits();

  // 1) Generation: charged proportionally to the returned token usage.
  const genResp = await request.post(`${API}/quests/generate/`, {
    headers: auth,
    data: { grade: "CE1", subject: "math", count: 2 },
  });
  expect(genResp.ok()).toBeTruthy();
  const gen = await genResp.json();
  const genCost = Math.max(1, Math.ceil(gen.usage.total_tokens / 500));
  expect(gen.cost).toBe(genCost);
  expect(await currentCredits()).toBe(creditsBefore - genCost);

  // 2) Quest creation: flat one-credit cost.
  const questResp = await request.post(`${API}/quests/`, {
    headers: auth,
    data: { title: "Quête usage", target_grade: "CE1" },
  });
  expect(questResp.ok()).toBeTruthy();
  const quest = await questResp.json();
  const creditsAfterQuest = creditsBefore - genCost - 1;
  expect(await currentCredits()).toBe(creditsAfterQuest);

  const versionsResp = await request.get(`${API}/quests/${quest.id}/versions/`, {
    headers: auth,
  });
  const versions = await versionsResp.json();
  const versionId = versions[0].id;

  // 3) Publishing: narration + hint are synthesized and billed per TTS tokens.
  const challengeResp = await request.post(
    `${API}/quests/${quest.id}/versions/${versionId}/challenges/`,
    {
      headers: auth,
      data: {
        subject: "math",
        input_type: "number_pad",
        display_text: "8 + 5 = ?",
        spoken_text: "Huit plus cinq égale quoi ?",
        hint_text: "Pense à compter sur tes doigts.",
        expected_answer: "13",
        recognition_mode: "numeric_digit",
        points: 15,
      },
    },
  );
  expect(challengeResp.ok()).toBeTruthy();

  const publishResp = await request.post(
    `${API}/quests/${quest.id}/versions/${versionId}/publish/`,
    { headers: auth },
  );
  expect(publishResp.ok()).toBeTruthy();

  // The TTS job runs asynchronously: wait until its usage is recorded on the
  // challenge (recorded in the same transaction as the credit debit).
  let ttsTokens = 0;
  await expect
    .poll(
      async () => {
        const versionResp = await request.get(`${API}/quests/${quest.id}/versions/${versionId}/`, {
          headers: auth,
        });
        const version = await versionResp.json();
        ttsTokens = version.challenges[0]?.tts_tokens ?? 0;
        return ttsTokens;
      },
      { timeout: 60_000 },
    )
    .toBeGreaterThan(0);

  const ttsCost = Math.max(1, Math.ceil(ttsTokens / 500));
  expect(await currentCredits()).toBe(creditsAfterQuest - ttsCost);
});
