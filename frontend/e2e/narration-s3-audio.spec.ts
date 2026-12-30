import { test, expect, type APIRequestContext } from "@playwright/test";

const API = "http://localhost:8000/api";

declare global {
  interface Window {
    __spoken: string[];
    __audioPlays: number;
  }
}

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

/** A tiny valid (silent) PCM WAV, used to satisfy the <audio> element's media decoder. */
function silentWav(durationMs = 1000): Buffer {
  const sampleRate = 8000;
  const numSamples = Math.floor((sampleRate * durationMs) / 1000);
  const bytesPerSample = 2;
  const dataSize = numSamples * bytesPerSample;
  const buffer = Buffer.alloc(44 + dataSize);
  buffer.write("RIFF", 0);
  buffer.writeUInt32LE(36 + dataSize, 4);
  buffer.write("WAVE", 8);
  buffer.write("fmt ", 12);
  buffer.writeUInt32LE(16, 16);
  buffer.writeUInt16LE(1, 20);
  buffer.writeUInt16LE(1, 22);
  buffer.writeUInt32LE(sampleRate, 24);
  buffer.writeUInt32LE(sampleRate * bytesPerSample, 28);
  buffer.writeUInt16LE(bytesPerSample, 32);
  buffer.writeUInt16LE(16, 34);
  buffer.write("data", 36);
  buffer.writeUInt32LE(dataSize, 40);
  return buffer;
}

/**
 * On the first question the S3 narration is fetched cold; a slow download must
 * not trip the browser speech-synthesis fallback. We hold the audio response
 * beyond the old 3s timeout and assert the player still uses the audio file
 * (calls play()) rather than speaking the question text aloud.
 */
test("first-question S3 narration is not raced by the TTS fallback", async ({ request, page }) => {
  const email = `narration-s3+${Date.now()}@example.com`;
  const access = await registerAndLogin(request, email);
  const auth = { Authorization: `Bearer ${access}` };
  const spoken = "Combien font deux plus deux ?";

  const questResp = await request.post(`${API}/quests/`, {
    headers: auth,
    data: { title: "Quête audio S3", target_grade: "CP" },
  });
  expect(questResp.ok()).toBeTruthy();
  const quest = await questResp.json();

  const versionsResp = await request.get(`${API}/quests/${quest.id}/versions/`, {
    headers: auth,
  });
  const versions = await versionsResp.json();
  const versionId = versions[0].id;

  const challengeResp = await request.post(
    `${API}/quests/${quest.id}/versions/${versionId}/challenges/`,
    {
      headers: auth,
      data: {
        subject: "math",
        input_type: "number_pad",
        display_text: spoken,
        spoken_text: spoken,
        expected_answer: "4",
        recognition_mode: "numeric_digit",
        points: 10,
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

  const childResp = await request.post(`${API}/auth/children/`, {
    headers: auth,
    data: { name: "Léa" },
  });
  expect(childResp.ok()).toBeTruthy();
  const child = await childResp.json();

  const publishResp = await request.post(
    `${API}/quests/${quest.id}/versions/${versionId}/publish/`,
    { headers: auth, data: { child_ids: [child.id] } },
  );
  expect(publishResp.ok()).toBeTruthy();
  const pin = (await publishResp.json()).share_links[0].pin as string;

  // Hold the S3 narration for longer than the old 3s fallback window, then
  // serve a valid audio file so the media element reaches `canplay`.
  await page.route("**/tts/**", async (route) => {
    await new Promise((resolve) => setTimeout(resolve, 4000));
    await route.fulfill({ status: 200, contentType: "audio/wav", body: silentWav() });
  });

  await page.addInitScript(() => {
    window.__spoken = [];
    window.__audioPlays = 0;
    const synth = window.speechSynthesis;
    synth.speak = (utterance) => {
      window.__spoken.push(utterance.text);
    };
    synth.cancel = () => {};
    // Record play() attempts without actually playing (avoids autoplay policy).
    HTMLMediaElement.prototype.play = function () {
      window.__audioPlays += 1;
      return Promise.resolve();
    };
  });

  await page.goto(`/play/${pin}`);

  await expect(page.getByText(spoken)).toBeVisible();

  // Let the delayed fetch resolve and the player reach the `canplay` branch.
  await page.waitForTimeout(5000);

  expect(await page.evaluate(() => window.__spoken)).not.toContain(spoken);
  expect(await page.evaluate(() => window.__audioPlays)).toBeGreaterThan(0);
});
