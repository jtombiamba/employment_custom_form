import api from "./client";
import type {
  Challenge,
  ChallengePayload,
  PaginatedQuests,
  PlaythroughReport,
  Quest,
  QuestCreatePayload,
  QuestReport,
  QuestVersion,
  ShareLink,
  UsageSummary,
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

export async function listQuests(page = 1, pageSize = 10): Promise<PaginatedQuests> {
  const { data } = await api.get<PaginatedQuests>("/quests/", {
    params: { page, page_size: pageSize },
  });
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

export async function getQuestReport(id: string): Promise<QuestReport> {
  const { data } = await api.get<QuestReport>(`/quests/${id}/report/`);
  return data;
}

export async function getUsageSummary(): Promise<UsageSummary> {
  const { data } = await api.get<UsageSummary>("/quests/usage/");
  return data;
}

export async function listShareLinks(questId: string): Promise<ShareLink[]> {
  const { data } = await api.get<{ share_links: ShareLink[] }>(`/quests/${questId}/links/`);
  return data.share_links;
}

export async function getPlaythroughReport(
  questId: string,
  playthroughId: string,
): Promise<PlaythroughReport> {
  const { data } = await api.get<PlaythroughReport>(
    `/quests/${questId}/playthroughs/${playthroughId}/report/`,
  );
  return data;
}

export async function listVersions(questId: string): Promise<QuestVersion[]> {
  const { data } = await api.get<QuestVersion[]>(`/quests/${questId}/versions/`);
  return data;
}

export async function createVersion(questId: string): Promise<QuestVersion> {
  const { data } = await api.post<QuestVersion>(`/quests/${questId}/versions/new/`);
  return data;
}

export async function getVersion(questId: string, versionId: string): Promise<QuestVersion> {
  const { data } = await api.get<QuestVersion>(`/quests/${questId}/versions/${versionId}/`);
  return data;
}

export interface PublishResult extends QuestVersion {
  share_links: ShareLink[];
}

export async function publishVersion(
  questId: string,
  versionId: string,
  childIds: string[],
): Promise<PublishResult> {
  const { data } = await api.post<PublishResult>(
    `/quests/${questId}/versions/${versionId}/publish/`,
    { child_ids: childIds },
  );
  return data;
}

export async function listChallenges(questId: string, versionId: string): Promise<Challenge[]> {
  const { data } = await api.get<Challenge[]>(
    `/quests/${questId}/versions/${versionId}/challenges/`,
  );
  return data;
}

export async function createChallenge(
  questId: string,
  versionId: string,
  payload: ChallengePayload,
): Promise<Challenge> {
  const { data } = await api.post<Challenge>(
    `/quests/${questId}/versions/${versionId}/challenges/`,
    payload,
  );
  return data;
}

export async function updateChallenge(
  questId: string,
  versionId: string,
  challengeId: string,
  payload: ChallengePayload,
): Promise<Challenge> {
  const { data } = await api.patch<Challenge>(
    `/quests/${questId}/versions/${versionId}/challenges/${challengeId}/`,
    payload,
  );
  return data;
}

export async function deleteChallenge(
  questId: string,
  versionId: string,
  challengeId: string,
): Promise<void> {
  await api.delete(`/quests/${questId}/versions/${versionId}/challenges/${challengeId}/`);
}

export async function reorderChallenges(
  questId: string,
  versionId: string,
  challengeIds: string[],
): Promise<void> {
  await api.post(`/quests/${questId}/versions/${versionId}/challenges/reorder/`, {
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
