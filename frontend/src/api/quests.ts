import api from "./client";
import type { Quest, QuestCreatePayload } from "../types/quests";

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
