import api from "./client";
import type {
  Challenge,
  ChallengePayload,
  Quest,
  QuestCreatePayload,
  QuestReport,
} from "../types/quests";

export interface QuestUpdatePayload {
  title?: string;
  description?: string;
  target_grade?: string;
  subject?: string;
  theme?: string;
  settings?: Record<string, unknown>;
  is_archived?: boolean;
}

export async function listQuests(): Promise<Quest[]> {
  const { data } = await api.get<Quest[]>("/quests/");
  return data;
}

export async function createQuest(payload: QuestCreatePayload): Promise<Quest> {
  const { data } = await api.post<Quest>("/quests/", payload);
  return data;
}

export async function getQuest(id: string): Promise<Quest> {
  const { data } = await api.get<Quest>(`/quests/${id}/`);
  return data;
}

export async function updateQuest(id: string, payload: QuestUpdatePayload): Promise<Quest> {
  const { data } = await api.patch<Quest>(`/quests/${id}/`, payload);
  return data;
}

export async function archiveQuest(id: string): Promise<void> {
  await api.delete(`/quests/${id}/`);
}

export async function publishQuest(id: string): Promise<Quest> {
  const { data } = await api.post<Quest>(`/quests/${id}/publish/`);
  return data;
}

export async function getQuestReport(id: string): Promise<QuestReport> {
  const { data } = await api.get<QuestReport>(`/quests/${id}/report/`);
  return data;
}

export async function listChallenges(questId: string): Promise<Challenge[]> {
  const { data } = await api.get<Challenge[]>(`/quests/${questId}/challenges/`);
  return data;
}

export async function createChallenge(
  questId: string,
  payload: ChallengePayload,
): Promise<Challenge> {
  const { data } = await api.post<Challenge>(`/quests/${questId}/challenges/`, payload);
  return data;
}

export async function updateChallenge(
  questId: string,
  challengeId: string,
  payload: ChallengePayload,
): Promise<Challenge> {
  const { data } = await api.patch<Challenge>(
    `/quests/${questId}/challenges/${challengeId}/`,
    payload,
  );
  return data;
}

export async function deleteChallenge(questId: string, challengeId: string): Promise<void> {
  await api.delete(`/quests/${questId}/challenges/${challengeId}/`);
}

export async function reorderChallenges(questId: string, challengeIds: string[]): Promise<void> {
  await api.post(`/quests/${questId}/challenges/reorder/`, {
    challenge_ids: challengeIds,
  });
}

export interface GenerateQuestPayload {
  grade: string;
  subject: string;
  topic?: string;
  count: number;
}

export async function generateQuestChallenges(
  payload: GenerateQuestPayload,
): Promise<ChallengePayload[]> {
  const { data } = await api.post<{ challenges: ChallengePayload[] }>("/quests/generate/", payload);
  return data.challenges;
}
