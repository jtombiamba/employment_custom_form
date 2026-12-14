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
| `VITE_NARRATION_TIMEOUT_MS` | Narration media-fetch fallback timeout (ms), default 3000 |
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
