import hashlib
import hmac
import secrets
from urllib.parse import urlparse

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

from app.core.config import get_settings
from app.core.security import CSRF_COOKIE_NAME

CSRF_HEADER_NAME = "x-csrf-token"
UNSAFE_METHODS = frozenset({"POST", "PUT", "PATCH", "DELETE"})


def generate_csrf_token(secret_key: str) -> str:
    """Generate an HMAC-SHA256 signed CSRF token."""
    nonce = secrets.token_urlsafe(32)
    sig = hmac.new(
        secret_key.encode("utf-8"),
        nonce.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    return f"{nonce}.{sig}"


def verify_csrf_token(token: str, secret_key: str) -> bool:
    """Verify the HMAC signature of a CSRF token."""
    if not token or "." not in token or not secret_key:
        return False
    nonce, sig = token.split(".", 1)
    if not nonce or not sig:
        return False
    expected_sig = hmac.new(
        secret_key.encode("utf-8"),
        nonce.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(expected_sig, sig)


def extract_origin(url_value: str) -> str | None:
    """Extract normalized scheme://netloc from an Origin/Referer/URL string."""
    stripped = url_value.strip()
    if not stripped:
        return None
    parsed = urlparse(stripped)
    scheme = parsed.scheme.lower()
    netloc = parsed.netloc.lower()
    if scheme not in ("http", "https") or not netloc:
        return None
    return f"{scheme}://{netloc}"


class CSRFMiddleware:
    """Two-layer CSRF protection for all unsafe HTTP methods.

    Layer 1: Validates Origin (or Referer fallback) against FRONTEND_ORIGIN when present.
    Layer 2: Enforces HMAC-signed double-submit cookie (wellnest_csrf) == X-CSRF-Token header.
    """

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        request = Request(scope)
        if request.method.upper() not in UNSAFE_METHODS:
            await self.app(scope, receive, send)
            return

        settings = get_settings()
        allowed_origin = extract_origin(settings.frontend_origin)

        origin_header = request.headers.get("origin")
        referer_header = request.headers.get("referer")
        if origin_header is not None:
            parsed_origin = extract_origin(origin_header)
            if parsed_origin is None or parsed_origin != allowed_origin:
                response = JSONResponse(
                    status_code=403,
                    content={"detail": "CSRF validation failed: invalid origin."},
                )
                await response(scope, receive, send)
                return
        elif referer_header is not None:
            parsed_referer = extract_origin(referer_header)
            if parsed_referer is None or parsed_referer != allowed_origin:
                response = JSONResponse(
                    status_code=403,
                    content={"detail": "CSRF validation failed: invalid referer."},
                )
                await response(scope, receive, send)
                return

        cookie_token = request.cookies.get(CSRF_COOKIE_NAME, "")
        header_token = request.headers.get(CSRF_HEADER_NAME, "")
        if not cookie_token or not header_token:
            response = JSONResponse(
                status_code=403,
                content={"detail": "CSRF token missing."},
            )
            await response(scope, receive, send)
            return

        if not hmac.compare_digest(cookie_token, header_token):
            response = JSONResponse(
                status_code=403,
                content={"detail": "CSRF token mismatch."},
            )
            await response(scope, receive, send)
            return

        if not verify_csrf_token(cookie_token, settings.secret_key):
            response = JSONResponse(
                status_code=403,
                content={"detail": "Invalid CSRF token."},
            )
            await response(scope, receive, send)
            return

        await self.app(scope, receive, send)
