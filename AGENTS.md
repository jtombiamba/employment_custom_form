# AGENTS.md

Guidance for AI coding agents (and humans) working in this repository.

## Project

Kids learning game: parents build versioned "quests" (math / reading
challenges), children answer them via a shared PIN (number pad, multiple
choice, or a handwriting pad), and results are reported/exported.

- `backend/` — Django 5 + DRF, Python 3.12, Celery + Redis, PostgreSQL, RustFS (S3).
- `frontend/` — React 18 + TypeScript + Vite + Tailwind, Zustand, Playwright (e2e).
- `infra/`, `docker-compose.yml`, `.github/` — deployment and CI.

## Commands

Backend tests (from `backend/`):

```bash
.venv/bin/python -m pytest
```

Dependencies are managed with `uv` (`uv sync`, `uv lock`). Ruff is enforced via
pre-commit (not installed in the venv): `pre-commit run --all-files`.

Seed the RAG curriculum corpus (downloads, chunks, embeds and stores the
official program PDFs listed in `apps/curriculum/seed/sources.json`):

```bash
python manage.py seed_curriculum              # all sources
python manage.py seed_curriculum --source URL # a single source
```

Frontend (from `frontend/`):

```bash
npm run build     # tsc -b && vite build
npm run lint      # eslint
npm run test      # vitest
npm run test:e2e  # playwright
```

## AI providers (backend)

AI capabilities are abstracted behind provider-agnostic facades that delegate
to a per-capability registry (`backend/apps/quests/services/providers/`).

- Capabilities: `text` (quest generation), `vision` (handwriting recognition),
  `tts` (narration), `embedding` (vector embeddings for RAG).
- Selection via `AI_TEXT_PROVIDER`, `AI_VISION_PROVIDER`, `AI_TTS_PROVIDER`,
  `AI_EMBEDDING_PROVIDER`, falling back to legacy `AI_PROVIDER`;
  `AI_MOCK=True` forces `mock`.
- Providers: `mock`, `qwen` (DashScope), `gemini` (OpenAI compatibility layer).
  `embedding` supports `mock` and `qwen` (`QWEN_EMBEDDING_MODEL`,
  `qwen3.7-text-embedding` by default). Qwen embeddings go through a dedicated
  Model Studio workspace endpoint (`QWEN_EMBEDDING_BASE_URL`,
  `https://{WorkspaceId}.ap-southeast-1.maas.aliyuncs.com/compatible-mode/v1`),
  not the text/vision gateway.
- TTS has a Gemini provider that uses the **native** REST API
  (`x-goog-api-key`, `POST /v1beta/interactions`) — not the OpenAI compatibility
  layer. It defaults to `gemini-3.8-flash-lite-tts` with the French Extended
  Voice Library voice `fr-fr-tutor-2`; the model returns complete WAV audio.
  Rate/tone is steered via `GEMINI_TTS_STYLE` (`speech_metadata.style`), since
  Gemini TTS has no numeric rate or language parameter (language is
  auto-detected from the text). The Qwen `qwen3-tts-flash` route remains
  available, and the frontend falls back to browser `speechSynthesis`.
- TTS uses `qwen3-tts-flash` on the international endpoint with a valid voice
  (e.g. `Cherry`, all standard voices support French). The DashScope intl
  gateway intermittently returns a misleading `400 "Invalid voice"` under
  rate-limit (`429`) pressure, so the TTS client is configured with extra
  retry headroom (`_clients.py`) and retries that transient error in
  `qwen.py`. When synthesis still fails, the job stores an empty audio URL and
  the frontend falls back to browser `speechSynthesis`.
- TTS also has an OpenRouter provider (`OPENROUTER_TTS_MODEL`,
  `google/gemini-3.8-flash-lite-tts` by default) that rides OpenRouter's
  aggregate quota behind an OpenAI-style `POST /api/v1/audio/speech` endpoint.
  It only accepts `pcm`/`wav` and OpenRouter's preset voice enum (`Kore`,
  `Puck`, ...), not the native `fr-fr-*` voices. Tone is steered via
  `OPENROUTER_TTS_INSTRUCTIONS` (sent upstream as `speech_metadata.style`);
  extra `speech_metadata` fields and generation config are passed through
  `OPENROUTER_TTS_PROVIDER_OPTIONS` (JSON, merged into `provider.options`
  keyed by provider slug).
- Providers use the `openai` SDK and accept an injectable `client` (dependency
  injection) for testing. Do not add `urllib3` back for AI calls.

Add a new provider by subclassing the Protocols in `providers/base.py` and
registering it in `providers/__init__.py`.

## Tracing & logging

- Correlation IDs come from `django-guid` (`X-Request-ID` header → `correlation_id`
  log field) and propagate into Celery workers via `CeleryIntegration`
  (`config/settings/base.py`), including the durable-job dispatch chain
  (`run_due_jobs` → `execute_job` → handler).
- OpenTelemetry is opt-in: `config/tracing.py` only enables the SDK and
  instruments Django/Celery when `OTEL_EXPORTER_OTLP_ENDPOINT` is set. WSGI/ASGI
  use service name `kids-learning-game`; the Celery worker uses
  `kids-learning-game-worker`. Spans export OTLP/HTTP to Tempo.
- Each AI provider call is wrapped by `ai_call`
  (`apps/quests/services/providers/tracing.py`), emitting an `ai.<capability>.call`
  span with `ai.provider`, `ai.capability`, `ai.model`, `correlation_id`,
  duration, tokens, and error status.
- Local observability stack: `infra/docker-compose.observability.yml` (Tempo,
  Loki, Promtail, Prometheus, Grafana on http://localhost:3001). See `infra/README.md`.

## Metrics (Prometheus)

- Metrics live in `apps/metrics/` (plain package, not a Django app):
  `metrics.py` (event counters + record helpers), `collectors.py` (scrape-time
  collectors), `views.py` (`/metrics`), `worker.py` (worker `/metrics` server).
- The web process serves `GET /metrics` (event counters + `BusinessMetricsCollector`,
  which derives durable-job and token-usage metrics from Postgres via
  `apps/jobs/selectors.py` / `apps/quests/selectors.py` — never touch the ORM
  directly). The Celery worker main process serves `CELERY_METRICS_PORT`
  (`9099`) with `WorkerMemoryCollector` (per-child `mem_rss`) and, when
  `PROMETHEUS_MULTIPROC_DIR` is set, a `MultiProcessCollector` aggregating the
  prefork children's in-process metrics (so worker-side TTS `ai_call` duration
  and the TTS circuit-breaker state are scraped). Both endpoints are gated by
  `METRICS_ENABLED`.
- Creation/engagement events (quests, versions, challenges, dictations, top-ups,
  playthroughs, attempts) are recorded at the write points; AI call duration and
  circuit-breaker state are recorded in the provider layer. Worker-side TTS
  `ai_call` duration and TTS circuit-breaker state are exposed on the worker
  endpoint via multiprocess mode; the web-only
  `kids_ai_call_duration_seconds`/`kids_circuit_breaker_state` series cover
  text + vision.

## RAG / curriculum

Quest generation is retrieval-augmented: the `apps/curriculum` app stores the
official program passages as embedded chunks, and `services/ai.py` injects the
most relevant ones into the generation prompt.

- Data lives in `apps/curriculum` with the same layering as the rest of the
  backend: `models.py` (data), `repositories.py` (writes), `selectors.py`
  (reads), `services/` (chunking, embedding, retrieval, ingest — never touch the
  ORM directly).
- Grades map to cycles: CP/CE1/CE2 → cycle 2, CM1/CM2 → cycle 3
  (`services/retrieval.py`). Grades are CP, CE1, CE2, CM1, CM2.
- Retrieval is best-effort: an empty corpus, unknown grade, or embedding error
  degrades to `[]` so generation never blocks on RAG. Controlled by
  `AI_RAG_ENABLED` and `AI_RAG_TOP_K`.
- `seed_curriculum` (see Commands) downloads the PDFs from
  `apps/curriculum/seed/sources.json`, chunks them and stores their embeddings;
  it is idempotent per source URL.

## Conventions

- Commit early and often at meaningful, testable milestones; keep each commit
  building and green.
- Never commit secrets or `.env`; use `.env.example` for documentation.
- `skills/` is untracked (gitignored) for local/personal scratch work.
- Follow existing code style; pre-commit hooks (ruff, prettier, eslint) run
  automatically on commit.
