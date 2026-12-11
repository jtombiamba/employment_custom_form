FROM python:3.12-slim AS builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Install apt packages
RUN apt-get update && apt-get upgrade -y && apt-get install --no-install-recommends -y \
  gcc \
  # postgres dependencies
  curl \
  libpq-dev \
  # PyGObject (pycairo) dependencies
  pkg-config \
  libcairo2-dev \
  python3-dev \
  libglib2.0-0 \
  libgirepository1.0-dev \
  gettext \
  openssh-client \
  && rm -rf /var/lib/apt/lists/*

# Install uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

# Copy dependency files
COPY pyproject.toml ./
COPY requirements.txt ./

# Install dependencies using uv (reads pyproject.toml, falls back to requirements.txt)
RUN --mount=type=cache,target=/root/.cache/uv \
    if [ -f pyproject.toml ]; then \
        uv pip install --system -e .; \
    else \
        uv pip install --system -r requirements.txt; \
    fi

# Final stage
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Install weasyprint runtime dependencies (Pango, Cairo, fonts)
# gettext is required by `manage.py compilemessages` (run in entrypoint.sh)
RUN apt-get update && apt-get install --no-install-recommends -y \
    libcairo2 \
    libpango-1.0-0 \
    libpangocairo-1.0-0 \
    libgdk-pixbuf-2.0-0 \
    libffi8 \
    shared-mime-info \
    fonts-liberation \
    gettext \
    ffmpeg \
    && rm -rf /var/lib/apt/lists/*

# Copy installed packages from builder
COPY --from=builder /usr/local/lib/python3.12/site-packages /usr/local/lib/python3.12/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin

COPY . .

# Ensure the entrypoint is executable and use it as the container entrypoint.
# It waits for PostgreSQL, compiles messages, and collects static files
# before running the command provided via CMD / docker-compose `command`.
RUN chmod +x /app/entrypoint.sh

EXPOSE 8000

ENTRYPOINT ["/app/entrypoint.sh"]

CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]
