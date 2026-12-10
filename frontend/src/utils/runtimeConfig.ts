const runtimeConfig = window.__RUNTIME_CONFIG__ || {
  API_BASE_URL: import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api",
};

export function getApiBaseUrl(): string {
  return runtimeConfig.API_BASE_URL;
}
