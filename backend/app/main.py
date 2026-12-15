import logging
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Request, Response, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.datastructures import MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.csrf import CSRFMiddleware
from app.core.logging import configure_logging
from app.database.session import check_database_health

logger = logging.getLogger(__name__)

_SENSITIVE_INPUT_FIELDS = frozenset(
    {"password", "current_password", "new_password", "content", "note", "token", "secret"}
)

SECURITY_HEADERS: dict[str, str] = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "strict-origin-when-cross-origin",
}


def apply_security_headers(response: Response) -> Response:
    """Attach standard security headers to an HTTP response."""
    for header_name, header_value in SECURITY_HEADERS.items():
        response.headers.setdefault(header_name, header_value)
    return response


class SecurityHeadersMiddleware:
    """ASGI middleware enforcing baseline HTTP security headers on all responses."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        async def send_with_headers(message: Message) -> None:
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                for header_name, header_value in SECURITY_HEADERS.items():
                    if header_name not in headers:
                        headers[header_name] = header_value
            await send(message)

        await self.app(scope, receive, send_with_headers)


def _scrub_validation_errors(errors: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Redact sensitive field values from Pydantic 422 validation error payloads."""
    sanitized: list[dict[str, Any]] = []
    for err in errors:
        item = dict(err)
        loc = item.get("loc") or ()
        if any(str(part).lower() in _SENSITIVE_INPUT_FIELDS for part in loc):
            item["input"] = "[REDACTED]"
        sanitized.append(item)
    return sanitized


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
    settings.validate_security_settings()
    configure_logging(settings.log_level)

    is_production = settings.app_env == "production"
    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        docs_url=None if is_production else "/docs",
        redoc_url=None if is_production else "/redoc",
        openapi_url=None if is_production else "/openapi.json",
    )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        cleaned = _scrub_validation_errors(list(exc.errors()))
        response = JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            content={"detail": jsonable_encoder(cleaned)},
        )
        return apply_security_headers(response)

    @app.exception_handler(Exception)
    async def generic_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled error during %s %s", request.method, request.url.path)
        response = JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": "Internal server error."},
        )
        return apply_security_headers(response)

    # Middleware runs in reverse registration order:
    # SecurityHeadersMiddleware (outermost) -> CORSMiddleware -> CSRFMiddleware (innermost).
    app.add_middleware(CSRFMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[settings.frontend_origin],
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "X-CSRF-Token"],
    )
    app.add_middleware(SecurityHeadersMiddleware)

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
