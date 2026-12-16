import api from "./client";
import type { AttemptResult, CompletionResult, PublicQuest } from "../types/quests";

export async function getPublicQuest(pin: string): Promise<PublicQuest> {
  const { data } = await api.get<PublicQuest>(`/public/quests/${pin}/`);
  return data;
}

export async function startPlaythrough(
  pin: string,
  childName?: string,
): Promise<{ playthrough_id: string }> {
  const { data } = await api.post<{ playthrough_id: string }>(
    `/public/quests/${pin}/playthroughs/`,
    { child_name: childName ?? "" },
  );
  return data;
}

export async function submitAttempt(
  playthroughId: string,
  challengeId: string,
  answer: string,
): Promise<AttemptResult> {
  const { data } = await api.post<AttemptResult>(
    `/public/playthroughs/${playthroughId}/attempts/`,
    { challenge_id: challengeId, answer },
  );
  return data;
}

export async function submitHandwritingAttempt(
  playthroughId: string,
  challengeId: string,
  imageBlob: Blob,
): Promise<AttemptResult> {
  const formData = new FormData();
  formData.append("challenge_id", challengeId);
  formData.append("image", imageBlob, "answer.png");
  const { data } = await api.post<AttemptResult>(
    `/public/playthroughs/${playthroughId}/attempts/`,
    formData,
    { headers: { "Content-Type": "multipart/form-data" } },
  );
  return data;
}

export async function completePlaythrough(playthroughId: string): Promise<CompletionResult> {
  const { data } = await api.post<CompletionResult>(
    `/public/playthroughs/${playthroughId}/complete/`,
    {},
  );
  return data;
}

export async function skipChallenge(
  playthroughId: string,
  challengeId: string,
): Promise<AttemptResult> {
  const { data } = await api.post<AttemptResult>(`/public/playthroughs/${playthroughId}/skip/`, {
    challenge_id: challengeId,
  });
  return data;
}
