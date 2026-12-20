#!/bin/sh
# Runtime config injection for build-once, deploy-anywhere
cat <<EOF > /usr/share/nginx/html/env-config.js
window.__RUNTIME_CONFIG__ = {
  API_BASE_URL: "${VITE_API_BASE_URL:-/api}",
  MEDIA_CDN_URL: "${VITE_MEDIA_CDN_URL:-}",
  NARRATION_TIMEOUT_MS: ${VITE_NARRATION_TIMEOUT_MS:-30000},
  FEATURES: "${VITE_FEATURES:-all}",
  APP_VERSION: "${APP_VERSION:-}"
};
EOF
