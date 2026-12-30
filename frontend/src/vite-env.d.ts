/// <reference types="vite/client" />

interface RuntimeConfig {
  API_BASE_URL: string;
  MEDIA_CDN_URL?: string;
  NARRATION_TIMEOUT_MS?: number;
  MAX_CHALLENGES_PER_QUEST?: number;
  FEATURES?: "all" | "forms" | "quests";
  APP_VERSION?: string;
}

interface Window {
  __RUNTIME_CONFIG__?: RuntimeConfig;
}
