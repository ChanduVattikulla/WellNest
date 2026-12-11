# WellNest Early Deployment Guide (Unified Origin)

WellNest uses a **unified-origin** production deployment (`deployment/Dockerfile` + `deployment/render.yaml`) so the React SPA and FastAPI `/api/v1/*` endpoints share one origin. This avoids cross-site cookie blocking on `*.onrender.com` and keeps `HttpOnly` + `SameSite=Lax` cookies functional across desktop and mobile browsers.

## Render Blueprint Deployment

1. Push the repository to GitHub/GitLab.
2. In Render, select **New -> Blueprint** and point to `deployment/render.yaml`.
3. Set `FRONTEND_ORIGIN` to your assigned Render URL (e.g., `https://wellnest.onrender.com`).
4. Verify `GET /health` returns HTTP `200` with `{"status": "ok", "database": "connected"}`.

## Notes on `DATABASE_URL` Driver Prefix

Render managed PostgreSQL injects `postgres://` or `postgresql://` connection strings. Ensure `backend/app/database/session.py` normalizes `postgres://` / `postgresql://` to `postgresql+psycopg://` for SQLAlchemy + psycopg v3.
