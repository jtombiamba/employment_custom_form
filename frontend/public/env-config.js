// Placeholder used in local/dev builds. At container runtime this file is
// overwritten by env-config.sh (docker-entrypoint.d) with real values.
window.__RUNTIME_CONFIG__ = {
  API_BASE_URL: "/api",
  MEDIA_CDN_URL: "",
  NARRATION_TIMEOUT_MS: 30000,
  FEATURES: "all",
  APP_VERSION: "",
};
