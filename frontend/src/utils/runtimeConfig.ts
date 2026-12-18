export type FeatureMode = "all" | "forms" | "quests";

export interface Features {
  forms: boolean;
  quests: boolean;
}

export const DEFAULT_NARRATION_TIMEOUT_MS = 3000;

const buildTimeConfig: RuntimeConfig = {
  API_BASE_URL: import.meta.env.VITE_API_BASE_URL || "/api",
  MEDIA_CDN_URL: import.meta.env.VITE_MEDIA_CDN_URL || "",
  NARRATION_TIMEOUT_MS: Number(import.meta.env.VITE_NARRATION_TIMEOUT_MS) || undefined,
  FEATURES: import.meta.env.VITE_FEATURES || "all",
};

// Runtime-injected config (env-config.js) overrides build-time values per key.
const runtimeInjected: Partial<RuntimeConfig> | undefined =
  typeof window !== "undefined" ? window.__RUNTIME_CONFIG__ : undefined;

const runtimeConfig: RuntimeConfig = {
  ...buildTimeConfig,
  ...(runtimeInjected || {}),
};

export function normalizeFeatureMode(raw: unknown): FeatureMode {
  if (raw === "forms" || raw === "quests" || raw === "all") return raw;
  return "all";
}

export function deriveFeatures(mode: FeatureMode): Features {
  return {
    forms: mode === "all" || mode === "forms",
    quests: mode === "all" || mode === "quests",
  };
}

export function deriveAppName(features: Features): string {
  return features.quests && !features.forms ? "Mes Quêtes d'Apprentissage" : "Custom Form Builder";
}

export function deriveHomePath(features: Features): string {
  return features.quests && !features.forms ? "/quests" : "/dashboard";
}

export function getFeatures(): Features {
  return deriveFeatures(normalizeFeatureMode(runtimeConfig.FEATURES));
}

export function getAppName(): string {
  return deriveAppName(getFeatures());
}

export function getHomePath(): string {
  return deriveHomePath(getFeatures());
}

export function getAppVersion(): string {
  return runtimeConfig.APP_VERSION || "";
}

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
