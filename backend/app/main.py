from pathlib import Path

from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.logging import configure_logging
from app.database.session import check_database_health


def _mount_static_spa(app: FastAPI, static_dir: str) -> None:
    """Serve built SPA assets on the same origin when STATIC_DIR is configured."""
    if not static_dir:
        return
    root = Path(static_dir).resolve()
    index_file = root / "index.html"
    if not index_file.is_file():
        return

    assets_dir = root / "assets"
    if assets_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="spa-assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_spa(full_path: str) -> FileResponse:
        if full_path == "api" or full_path.startswith("api/") or full_path == "health":
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")
        candidate = (root / full_path).resolve()
        if candidate.is_relative_to(root) and candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(index_file)


def create_app() -> FastAPI:
    """Create and configure the WellNest FastAPI application."""
    settings = get_settings()
    configure_logging(settings.log_level)

    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        docs_url="/docs",
        redoc_url="/redoc",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=[settings.frontend_origin],
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "X-CSRF-Token"],
    )

    @app.get("/health", tags=["health"])
    def health_check() -> JSONResponse:
        """Report service and PostgreSQL connectivity health."""
        db_ok, reason = check_database_health()
        if db_ok:
            return JSONResponse(
                status_code=status.HTTP_200_OK,
                content={
                    "status": "ok",
                    "database": "connected",
                    "environment": settings.app_env,
                },
            )
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "status": "degraded",
                "database": "unavailable",
                "detail": reason or "Database unavailable",
                "environment": settings.app_env,
            },
        )

    app.include_router(api_router, prefix="/api/v1")
    _mount_static_spa(app, settings.static_dir)
    return app


app = create_app()
