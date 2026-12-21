"""Standardized API error envelope and exception handlers."""

from typing import Any, Dict, Optional
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


class AquaPlanError(Exception):
    """Application domain/infrastructure error with localized message key."""

    def __init__(
        self,
        code: str,
        message_key: str,
        detail: str,
        status_code: int = 400,
        meta: Optional[Dict[str, Any]] = None,
    ) -> None:
        self.code = code
        self.message_key = message_key
        self.detail = detail
        self.status_code = status_code
        self.meta = meta or {}
        super().__init__(detail)


def error_envelope(
    code: str,
    message_key: str,
    detail: str,
    meta: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Build consistent JSON error response structure."""
    return {
        "error": {
            "code": code,
            "message_key": message_key,
            "detail": detail,
            "meta": meta or {},
        }
    }


def register_exception_handlers(app: FastAPI) -> None:
    """Register global JSON exception handlers on FastAPI."""

    @app.exception_handler(AquaPlanError)
    async def aquaplan_error_handler(_: Request, exc: AquaPlanError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content=error_envelope(exc.code, exc.message_key, exc.detail, exc.meta),
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(_: Request, exc: RequestValidationError) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content=error_envelope(
                code="VALIDATION_ERROR",
                message_key="errors.validation_failed",
                detail="Input validation failed.",
                meta={"fields": exc.errors()},
            ),
        )

    @app.exception_handler(HTTPException)
    async def http_error_handler(_: Request, exc: HTTPException) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content=error_envelope(
                code=f"HTTP_{exc.status_code}",
                message_key="errors.http_error",
                detail=str(exc.detail),
            ),
        )