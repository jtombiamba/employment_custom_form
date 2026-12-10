import api from "./client";
import type { Form, FormVersion, Question } from "../types";

export interface FormListResponse extends Form {
  versions_count: number;
  latest_version: FormVersion | null;
}

export interface FormCreatePayload {
  title: string;
  description?: string;
}

export interface FormUpdatePayload {
  title?: string;
  description?: string;
  is_archived?: boolean;
}

export interface QuestionReorderPayload {
  question_ids: string[];
}

export async function listForms(): Promise<FormListResponse[]> {
  const { data } = await api.get<FormListResponse[]>("/forms/");
  return data;
}

export async function createForm(payload: FormCreatePayload): Promise<FormListResponse> {
  const { data } = await api.post<FormListResponse>("/forms/", payload);
  return data;
}

export async function getForm(id: string): Promise<FormListResponse> {
  const { data } = await api.get<FormListResponse>(`/forms/${id}/`);
  return data;
}

export async function updateForm(
  id: string,
  payload: FormUpdatePayload,
): Promise<FormListResponse> {
  const { data } = await api.patch<FormListResponse>(`/forms/${id}/`, payload);
  return data;
}

export async function archiveForm(id: string): Promise<void> {
  await api.delete(`/forms/${id}/`);
}

export async function listVersions(formId: string): Promise<FormVersion[]> {
  const { data } = await api.get<FormVersion[]>(`/forms/${formId}/versions/`);
  return data;
}

export async function createVersion(formId: string): Promise<{ id: string }> {
  const { data } = await api.post<{ id: string }>(`/forms/${formId}/versions/new/`);
  return data;
}

export async function getVersion(formId: string, versionId: string): Promise<FormVersion> {
  const { data } = await api.get<FormVersion>(`/forms/${formId}/versions/${versionId}/`);
  return data;
}

export async function validateVersion(formId: string, versionId: string): Promise<FormVersion> {
  const { data } = await api.post<FormVersion>(`/forms/${formId}/versions/${versionId}/validate/`);
  return data;
}

export async function unvalidateVersion(formId: string, versionId: string): Promise<FormVersion> {
  const { data } = await api.post<FormVersion>(
    `/forms/${formId}/versions/${versionId}/unvalidate/`,
  );
  return data;
}

export async function listQuestions(formId: string, versionId: string): Promise<Question[]> {
  const { data } = await api.get<Question[]>(`/forms/${formId}/versions/${versionId}/questions/`);
  return data;
}

export async function createQuestion(
  formId: string,
  versionId: string,
  payload: Partial<Question>,
): Promise<Question> {
  const { data } = await api.post<Question>(
    `/forms/${formId}/versions/${versionId}/questions/`,
    payload,
  );
  return data;
}

export async function updateQuestion(
  formId: string,
  versionId: string,
  questionId: string,
  payload: Partial<Question>,
): Promise<Question> {
  const { data } = await api.patch<Question>(
    `/forms/${formId}/versions/${versionId}/questions/${questionId}/`,
    payload,
  );
  return data;
}

export async function deleteQuestion(
  formId: string,
  versionId: string,
  questionId: string,
): Promise<void> {
  await api.delete(`/forms/${formId}/versions/${versionId}/questions/${questionId}/`);
}

export async function reorderQuestions(
  formId: string,
  versionId: string,
  questionIds: string[],
): Promise<void> {
  await api.post(`/forms/${formId}/versions/${versionId}/questions/reorder/`, {
    question_ids: questionIds,
  });
}
