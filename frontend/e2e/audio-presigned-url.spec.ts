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
 * The backend stores only the object key (``tts/{version}/{challenge}.mp3``)
 * in ``Challenge.audio_url``. When the public quest is served, that key must be
 * resolved into a presigned URL the browser can fetch directly from RustFS.
 */
test("public quest serves a presigned URL from a stored audio key", async ({ request, page }) => {
  const email = `audio+${Date.now()}@example.com`;
  const access = await registerAndLogin(request, email);
  const auth = { Authorization: `Bearer ${access}` };

  const questResp = await request.post(`${API}/quests/`, {
    headers: auth,
    data: { title: "Quête audio", target_grade: "CE1" },
  });
  expect(questResp.ok()).toBeTruthy();
  const quest = await questResp.json();

  const versionsResp = await request.get(`${API}/quests/${quest.id}/versions/`, {
    headers: auth,
  });
  const versions = await versionsResp.json();
  const versionId = versions[0].id;

  // Empty narration text keeps the publish-time TTS pipeline from touching the
  // audio key, so the value we store below is the only thing in the DB.
  const challengeResp = await request.post(
    `${API}/quests/${quest.id}/versions/${versionId}/challenges/`,
    {
      headers: auth,
      data: {
        subject: "math",
        input_type: "number_pad",
        display_text: "",
        spoken_text: "",
        expected_answer: "13",
        recognition_mode: "numeric_digit",
        points: 15,
      },
    },
  );
  expect(challengeResp.ok()).toBeTruthy();
  const challenge = await challengeResp.json();

  const key = `tts/${versionId}/${challenge.id}.mp3`;
  const patchResp = await request.patch(
    `${API}/quests/${quest.id}/versions/${versionId}/challenges/${challenge.id}/`,
    { headers: auth, data: { audio_url: key } },
  );
  expect(patchResp.ok()).toBeTruthy();

  const publishResp = await request.post(
    `${API}/quests/${quest.id}/versions/${versionId}/publish/`,
    { headers: auth },
  );
  expect(publishResp.ok()).toBeTruthy();
  const pin = (await publishResp.json()).share_pin as string;

  // The public API must resolve the stored key to a signed URL (it carries a
  // signature query param) and never leak the raw key.
  const publicPromise = page.waitForResponse((r) => r.url().includes(`/public/quests/${pin}/`));
  const audioRequestPromise = page.waitForRequest((r) => r.url().includes(key));

  await page.goto(`/play/${pin}`);

  const publicResp = await publicPromise;
  const servedAudioUrl = (await publicResp.json()).challenges[0].audio_url as string;
  expect(servedAudioUrl).toMatch(/^https?:\/\//);
  expect(servedAudioUrl).toContain(key);
  expect(servedAudioUrl).toContain("Signature");
  expect(servedAudioUrl).not.toBe(key);

  // The browser must fetch exactly that signed URL.
  const audioRequest = await audioRequestPromise;
  expect(audioRequest.url()).toBe(servedAudioUrl);
});
