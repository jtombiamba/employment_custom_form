# Infrastructure

Docker Compose configurations and deployment files for the Custom Form Builder.

## Directory Structure

```
infra/
├── docker-compose.dev.yml     # Development (builds locally, includes Mailhog)
├── docker-compose.prod.yml    # Production (pulls images from GHCR)
├── .env.production.example    # Template for production environment variables
└── nginx.conf.example         # Production Nginx reverse proxy config
```

## Development

```bash
# From the project root
docker compose up --build

# Or directly from infra
docker compose -f infra/docker-compose.dev.yml up --build
```

This starts:
- **PostgreSQL 16** — database
- **RustFS** — S3-compatible object storage
- **Redis** — Celery broker
- **Mailhog** — email testing (UI at http://localhost:8025)
- **Backend** — Django dev server with hot reload
- **Celery Worker** — async task processing
- **Celery Beat** — scheduled tasks (token expiry cleanup)
- **Frontend** — Nginx serving the Vite-built React app

## Testing from a remote device (ngrok)

To exercise the production request path (same-origin `/api` through the reverse
proxy) from a phone or an external browser, expose the **frontend** rather than
the backend:

```bash
ngrok http 3000   # or :80, whichever the frontend nginx is published on
```

Then open the ngrok URL in the remote browser and keep `VITE_API_BASE_URL=/api`
(the default). The frontend's nginx proxies `location /api` to `backend:8000`, so
API calls and cookie/session handling stay same-origin — no CORS or `SameSite`
issues.

Exposing the backend directly via ngrok and setting `VITE_API_BASE_URL` to the
ngrok host works for anonymous `/public/` endpoints, but it breaks the
refresh-token cookie across origins and requires CORS configuration, so prefer
the frontend proxy.

### Audio under ngrok (avoid `blocked_by_orb`)

TTS narration is served as an S3 **presigned URL** whose host is
`RUSTFS_PUBLIC_ENDPOINT`. If that host differs from the frontend's origin, the
browser's `<audio>` request is cross-origin, and ngrok's free-tier
"browser warning" interstitial (`ERR_NGROK_6024`) answers it with HTML that
Chrome then blocks via ORB (`net::ERR_BLOCKED_BY_ORB`).

Fix it by making audio same-origin with the frontend:

1. The frontend nginx already proxies the bucket path — `location /form-pdfs/`
   → `rustfs:9000` (see `frontend/nginx.conf`).
2. Point `RUSTFS_PUBLIC_ENDPOINT` at the **same** origin the frontend is served
   from, i.e. your ngrok URL:

   ```env
   RUSTFS_PUBLIC_ENDPOINT=https://<your-ngrok-dev-domain>.ngrok-free.dev
   ```

3. Use one tunnel and (ideally) a stable dev domain so the hostname — and the
   7-day "Visit" cookie — survive restarts:

   ```bash
   ngrok http 3000 --url https://<your-ngrok-dev-domain>.ngrok-free.dev
   ```

4. Rebuild the frontend image after changing `nginx.conf`:

   ```bash
   docker compose -f infra/docker-compose.dev.yml build frontend
   ```

Open the ngrok URL once and click **Visit**. The page, API calls, and audio now
share one origin, so ngrok's cookie covers them all. Only `GET` requests with a
browser `User-Agent` trigger the warning; `POST` calls and non-browser clients
are never intercepted.

## Backend Entrypoint

The backend image uses [`backend/entrypoint.sh`](../backend/entrypoint.sh) as its
`ENTRYPOINT`. Before running the container command, it:

1. Compiles translation messages (`manage.py compilemessages`).
2. Collects static files (`manage.py collectstatic --noinput`).
3. Waits for PostgreSQL to become available (using the `DB_*` environment
   variables, with sensible defaults matching `config/settings/base.py`).

It then `exec`s the command provided via `CMD` or the compose `command` field.
Because the entrypoint runs for every service built from the backend image
(`backend`, `celery_worker`, `celery_beat`), the database wait also protects the
Celery services from starting before PostgreSQL is ready.

## Observability (traces, logs & metrics)

A Grafana LGTM stack (Tempo + Loki + Promtail + Prometheus + Grafana) ships
traces, logs, and Prometheus metrics locally. Backend traces are exported via
OpenTelemetry (OTLP/HTTP) only when `OTEL_EXPORTER_OTLP_ENDPOINT` is set.

```bash
# Start the app and the observability stack together:
OTEL_EXPORTER_OTLP_ENDPOINT=http://tempo:4318 \
  docker compose -f infra/docker-compose.dev.yml \
                 -f infra/docker-compose.observability.yml up --build
```

Or set `OTEL_EXPORTER_OTLP_ENDPOINT=http://tempo:4318` in `infra/.env`.

Grafana is exposed at http://localhost:3001 (anonymous, local only) with the
Prometheus (metrics), Loki (logs), and Tempo (traces) datasources and an
"AI Provider Observability" + "Business Metrics" dashboard.

### Metrics

Prometheus scrapes two targets:

- `backend:8000/metrics` — event counters (quests, versions, challenges,
  dictations, top-ups, playthroughs, attempts), AI call duration, circuit
  breaker state, and database-derived metrics (durable jobs, token usage).
- `celery_worker:9099/metrics` — per-child worker memory (`mem_rss`) plus
  in-process metrics (TTS AI call duration, circuit-breaker state) aggregated
  from the prefork children via `prometheus_client` multiprocess mode
  (`PROMETHEUS_MULTIPROC_DIR`, mounted as an ephemeral `tmpfs`).

The worker metrics server is started on `worker_ready` in the worker main
process and is controlled by `METRICS_ENABLED` (default `True`) and
`CELERY_METRICS_PORT` (default `9099`). The web endpoint is served under
`/metrics` and gated by the same `METRICS_ENABLED` flag.

Traces flow: Django/Celery spans → Tempo (`:4318`); logs flow: container stdout
→ Promtail → Loki. Each AI provider call emits an `ai.<capability>.call` span
tagged with `correlation_id`, so a request trace can be joined to its logs by
that ID.

## Production

### CI/CD Flow

1. **CI** (`.github/workflows/ci.yml`): On push to `main`:
   - Lint backend (Ruff) and frontend (TypeScript)
   - Run backend tests
   - Build Docker images and push to GHCR

2. **Deploy** (`.github/workflows/deploy.yml`): After successful CI:
   - Pull latest images on the production server
   - Start containers with `docker compose up -d`
   - Run migrations

### Required GitHub Secrets

| Secret | Description |
|--------|-------------|
| `DJANGO_SECRET_KEY` | Django SECRET_KEY |
| `DB_NAME` | Database name |
| `DB_USER` | Database user |
| `DB_PASSWORD` | Database password |
| `ALLOWED_HOSTS` | Comma-separated allowed hosts |
| `RUSTFS_ACCESS_KEY` | RustFS access key |
| `RUSTFS_SECRET_KEY` | RustFS secret key |
| `RUSTFS_BUCKET` | RustFS bucket name |
| `RUSTFS_USE_SSL` | Whether to use SSL for RustFS |
| `RUSTFS_PUBLIC_ENDPOINT` | Public endpoint for browser-facing presigned URLs (empty = internal endpoint) |
| `EMAIL_HOST` | SMTP host |
| `EMAIL_PORT` | SMTP port |
| `EMAIL_HOST_USER` | SMTP username |
| `EMAIL_HOST_PASSWORD` | SMTP password |
| `DEFAULT_FROM_EMAIL` | From address for emails |
| `CORS_ALLOWED_ORIGINS` | CORS allowed origins |
| `FRONTEND_URL` | Public frontend URL |
| `VITE_API_BASE_URL` | API base URL for frontend |
| `VITE_NARRATION_TIMEOUT_MS` | Narration download stall timeout (ms), default 30000 |
| `VITE_FEATURES` | Feature set exposed by the frontend: `all`, `forms`, or `quests` (default `all`) |
| `DEPLOY_HOST` | Production server hostname |
| `DEPLOY_USER` | SSH user for deployment |
| `DEPLOY_SSH_KEY` | SSH private key for deployment |

### Manual Deploy

```bash
# On the production server
cp infra/.env.production.example .env.production
# Edit .env.production with actual values

IMAGE_PREFIX=ghcr.io/your-org/employment_custom_form \
  docker compose -f infra/docker-compose.prod.yml pull

IMAGE_PREFIX=ghcr.io/your-org/employment_custom_form \
  docker compose -f infra/docker-compose.prod.yml up -d

IMAGE_PREFIX=ghcr.io/your-org/employment_custom_form \
  docker compose -f infra/docker-compose.prod.yml run --rm backend python manage.py migrate --no-input
```

## Nginx (Optional)

If you're not using an external reverse proxy (e.g., Cloudflare, AWS ALB), uncomment the `nginx` service in `docker-compose.prod.yml` and provide the `nginx.conf` and SSL certs:

```bash
mkdir -p infra/certs
# Place fullchain.pem and privkey.pem in infra/certs/
cp infra/nginx.conf.example infra/nginx.conf
# Edit nginx.conf with your domain
```
