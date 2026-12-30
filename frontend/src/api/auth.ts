import api from "./client";

export interface LoginCredentials {
  email: string;
  password: string;
}

export interface RegisterData {
  email: string;
  password: string;
  first_name?: string;
  last_name?: string;
}

export interface AuthResponse {
  access: string;
  refresh: string;
  user: User;
}

export interface User {
  id: string;
  email: string;
  first_name: string;
  last_name: string;
  credits: number;
  created_at: string;
}

export async function login(credentials: LoginCredentials): Promise<AuthResponse> {
  const { data } = await api.post<AuthResponse>("/auth/login/", credentials);
  return data;
}

export async function register(data: RegisterData): Promise<User> {
  const { data: userData } = await api.post<User>("/auth/register/", data);
  return userData;
}

export async function logout(refreshToken?: string): Promise<void> {
  await api.post("/auth/logout/", refreshToken ? { refresh: refreshToken } : {});
}

export async function getMe(): Promise<User> {
  const { data } = await api.get<User>("/auth/me/");
  return data;
}

export interface SessionResponse {
  access: string;
  user: User;
}

export async function getSession(): Promise<SessionResponse> {
  const { data } = await api.get<SessionResponse>("/auth/session/");
  return data;
}

export async function topup(): Promise<User> {
  const { data } = await api.post<User>("/auth/topup/");
  return data;
}

export async function refreshToken(refresh: string): Promise<{ access: string }> {
  const { data } = await api.post<{ access: string }>("/auth/refresh/", { refresh });
  return data;
}
