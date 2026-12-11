# WellNest — Mental Wellness Journal

WellNest is a personal mental wellness and habit-tracking platform built with **React + Vite + TypeScript + Tailwind CSS** on the frontend and **Python + FastAPI + SQLAlchemy + Alembic + PostgreSQL** on the backend.

## Project Documentation

- [Software Requirements Specification (SRS v1.0)](docs/WellNest_SRS_v1.0.md)
- [Master Development Prompt](docs/WellNest_Antigravity_Master_Prompt.md)
- [System Architecture & Phase 0 Decisions](docs/architecture.md)
- [Phased Development Plan & Testing Strategy](docs/development-plan.md)

## Repository Structure

- `backend/` — FastAPI modular monolith, SQLAlchemy 2.x models, Alembic migrations, Pytest suite
- `frontend/` — React + Vite + TypeScript + Tailwind CSS SPA, Vitest + React Testing Library suite
- `docs/` — Product SRS, architecture baseline, and phased development plan
- `deployment/` — Unified-origin Docker & Render Blueprint templates (`Dockerfile`, `render.yaml`)

## Prerequisites

- **Python** `3.14.x` (verified on `3.14.3`)
- **Node.js** `24.x` & **npm** `11.x`
- **PostgreSQL** `16+` (verified locally on PostgreSQL `18.2` with `btree_gist`)

## Environment Setup

1. Copy `.env.example` to `.env` (at repo root or inside `backend/.env` / `frontend/.env`) and fill in your local PostgreSQL credentials:
   ```bash
   cp .env.example .env
   ```
2. Create local PostgreSQL databases for development and isolated testing:
   ```sql
   CREATE USER wellnest WITH PASSWORD 'your_local_password';
   CREATE DATABASE wellnest_dev OWNER wellnest;
   CREATE DATABASE wellnest_test OWNER wellnest;
   ```
   > **Test DB Safety Guard:** Tests require `APP_ENV=test` and `TEST_DATABASE_URL` pointing to a local `*_test` database. Tests never fall back to `DATABASE_URL`.

## Backend Setup & Run

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# Run database migrations (once schema migrations are added)
.\.venv\Scripts\alembic.exe upgrade head

# Start development API server
.\.venv\Scripts\uvicorn.exe app.main:app --reload --host 127.0.0.1 --port 8000
```

Health check: `GET http://127.0.0.1:8000/health`

### Backend Tests & Linting

```powershell
cd backend
# Unit tests (no live DB required for guard tests)
.\.venv\Scripts\pytest.exe tests/unit -v

# Full test suite (requires APP_ENV=test and TEST_DATABASE_URL set)
$env:APP_ENV = "test"
$env:TEST_DATABASE_URL = "postgresql+psycopg://wellnest:<password>@localhost:5432/wellnest_test"
.\.venv\Scripts\pytest.exe -v

# Linter
.\.venv\Scripts\ruff.exe check app tests
```

## Frontend Setup & Run

```powershell
cd frontend
npm install

# Start Vite dev server
npm run dev
```

Frontend URL: `http://127.0.0.1:5173`

### Frontend Tests, Typecheck, Build & Lint

```powershell
cd frontend
npm run typecheck
npm run lint
npm test
npm run build
```
