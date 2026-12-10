#!/bin/sh
# Runtime config injection for build-once, deploy-anywhere
cat <<EOF > /usr/share/nginx/html/env-config.js
window.__RUNTIME_CONFIG__ = {
  API_BASE_URL: "${VITE_API_BASE_URL:-http://localhost:8000/api}"
};
EOF
