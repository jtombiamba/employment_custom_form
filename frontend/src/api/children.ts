import api from "./client";
import type { Child } from "../types/quests";

export async function listChildren(): Promise<Child[]> {
  const { data } = await api.get<Child[]>("/auth/children/");
  return data;
}

export async function createChild(name: string): Promise<Child> {
  const { data } = await api.post<Child>("/auth/children/", { name });
  return data;
}

export async function renameChild(id: string, name: string): Promise<Child> {
  const { data } = await api.patch<Child>(`/auth/children/${id}/`, { name });
  return data;
}

export async function deleteChild(id: string): Promise<void> {
  await api.delete(`/auth/children/${id}/`);
}
