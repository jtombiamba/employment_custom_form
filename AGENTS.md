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
  `tts` (narration).
- Selection via `AI_TEXT_PROVIDER`, `AI_VISION_PROVIDER`, `AI_TTS_PROVIDER`,
  falling back to legacy `AI_PROVIDER`; `AI_MOCK=True` forces `mock`.
- Providers: `mock`, `qwen` (DashScope), `gemini` (OpenAI compatibility layer).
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
- Providers use the `openai` SDK and accept an injectable `client` (dependency
  injection) for testing. Do not add `urllib3` back for AI calls.

Add a new provider by subclassing the Protocols in `providers/base.py` and
registering it in `providers/__init__.py`.

## Conventions

- Commit early and often at meaningful, testable milestones; keep each commit
  building and green.
- Never commit secrets or `.env`; use `.env.example` for documentation.
- `skills/` is untracked (gitignored) for local/personal scratch work.
- Follow existing code style; pre-commit hooks (ruff, prettier, eslint) run
  automatically on commit.
