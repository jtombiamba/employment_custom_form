import api from "./client";
import type { Question } from "../types"; // FormVersion, 

export interface SendFormPayload {
  emails: string; // semicolon-separated
}

export interface PublicForm {
  form_id: string;
  form_title: string;
  form_description: string;
  version_number: number;
  questions: Question[];
}

export interface SubmitPayload {
  answers: Record<string, string>;
}

export interface ResponseData {
  id: string;
  submitted_at: string;
  response_data: Record<string, string>;
  answers: Array<{
    id: string;
    question_id: string;
    question_title?: string;
    value: string;
  }>;
  interviewee_email?: string;
}

export async function sendForm(
  formId: string,
  versionId: string,
  payload: SendFormPayload,
): Promise<{ message: string }> {
  const { data } = await api.post<{ message: string }>(
    `/forms/${formId}/versions/${versionId}/send/`,
    payload,
  );
  return data;
}

export async function getPublicForm(token: string): Promise<PublicForm> {
  const { data } = await api.get<PublicForm>(`/public/forms/t/${token}/`);
  return data;
}

export async function submitForm(
  token: string,
  payload: SubmitPayload,
): Promise<{ message: string }> {
  const { data } = await api.post<{ message: string }>(
    `/public/forms/t/${token}/submit/`,
    payload,
  );
  return data;
}

export async function getMyResponse(token: string): Promise<ResponseData> {
  const { data } = await api.get<ResponseData>(`/public/forms/t/${token}/my-response/`);
  return data;
}

export async function listResponses(
  formId: string,
  versionId: string,
): Promise<ResponseData[]> {
  const { data } = await api.get<ResponseData[]>(
    `/forms/${formId}/versions/${versionId}/responses/`,
  );
  return data;
}

export async function getResponse(
  formId: string,
  versionId: string,
  responseId: string,
): Promise<ResponseData> {
  const { data } = await api.get<ResponseData>(
    `/forms/${formId}/versions/${versionId}/responses/${responseId}/`,
  );
  return data;
}
