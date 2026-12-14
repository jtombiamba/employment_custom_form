/// <reference types="vite/client" />

interface RuntimeConfig {
  API_BASE_URL: string;
  MEDIA_CDN_URL?: string;
  NARRATION_TIMEOUT_MS?: number;
}

interface Window {
  __RUNTIME_CONFIG__?: RuntimeConfig;
}
