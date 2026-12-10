# Custom Form Builder

A full-stack web application for building versioned custom forms, sending them to interviewees, collecting responses, and exporting results as PDF.

## Tech Stack

- **Frontend**: React 18 + TypeScript + Vite + Tailwind CSS
- **Backend**: Django 5.x + Django REST Framework
- **Auth**: JWT (djangorestframework-simplejwt)
- **Database**: PostgreSQL 16
- **File Storage**: RustFS (S3-compatible)
- **Async**: Celery + Redis
- **PDF**: WeasyPrint (server-side)

## Getting Started

### Prerequisites

- Docker & Docker Compose
- Node.js 22+ (for local frontend development)
- Python 3.12+ (for local backend development)

### Quick Start

```bash
# Copy environment file
cp .env.example .env

# Start all services
docker compose up --build

# Frontend: http://localhost:3000
# Backend API: http://localhost:8000/api
# Django Admin: http://localhost:8000/admin
```

### Local Development

**Backend (with uv — recommended):**
```bash
cd backend
uv sync
uv run python manage.py migrate
uv run python manage.py runserver
```

**Backend (with pip):**
```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

**Frontend:**
```bash
cd frontend
npm install
npm run dev
```

## Architecture

See [plans/custom_form.md](plans/custom_form.md) for the full architecture and implementation plan.

## License

MIT
