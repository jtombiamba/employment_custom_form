const runtimeConfig = window.__RUNTIME_CONFIG__ || {
  API_BASE_URL: import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api",
  MEDIA_CDN_URL: import.meta.env.VITE_MEDIA_CDN_URL || "",
  NARRATION_TIMEOUT_MS: Number(import.meta.env.VITE_NARRATION_TIMEOUT_MS) || undefined,
};

export const DEFAULT_NARRATION_TIMEOUT_MS = 3000;

export function getApiBaseUrl(): string {
  return runtimeConfig.API_BASE_URL;
}

export function getNarrationTimeoutMs(): number {
  const raw = runtimeConfig.NARRATION_TIMEOUT_MS ?? DEFAULT_NARRATION_TIMEOUT_MS;
  const parsed = Number(raw);
  return Number.isFinite(parsed) && parsed > 0 ? parsed : DEFAULT_NARRATION_TIMEOUT_MS;
}

export function resolveMediaUrl(path: string): string {
  if (!path) return "";
  if (/^https?:\/\//.test(path)) return path;
  const cdn = runtimeConfig.MEDIA_CDN_URL;
  if (cdn) return `${cdn.replace(/\/$/, "")}${path}`;
  // Fallback: derive media host from the API base URL (strip the /api suffix).
  const apiBase = getApiBaseUrl();
  const host = apiBase.replace(/\/api\/?$/, "");
  return `${host}${path}`;
}
