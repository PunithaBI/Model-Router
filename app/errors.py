"""Custom exceptions and a single error-envelope handler — same pattern as
Stage 1, extended with LLM-specific failure modes."""
from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


class AppError(Exception):
    status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
    error_type = "internal_error"

    def __init__(self, message: str, details: dict | None = None):
        self.message = message
        self.details = details or {}
        super().__init__(message)


class ValidationFailedError(AppError):
    status_code = status.HTTP_422_UNPROCESSABLE_ENTITY
    error_type = "validation_error"


class ModelRefusalError(AppError):
    """The model declined to answer. Not retried — a refusal is usually a
    deliberate policy decision, not a transient failure."""
    status_code = status.HTTP_422_UNPROCESSABLE_ENTITY
    error_type = "model_refusal"


class ModelTimeoutError(AppError):
    status_code = status.HTTP_504_GATEWAY_TIMEOUT
    error_type = "model_timeout"


class AllModelsFailedError(AppError):
    """Primary AND fallback both failed — fail closed, nothing left to try."""
    status_code = status.HTTP_502_BAD_GATEWAY
    error_type = "all_models_failed"


class RequestNotFoundError(AppError):
    status_code = status.HTTP_404_NOT_FOUND
    error_type = "not_found"


def _envelope(error_type: str, message: str, details: dict | None = None) -> dict:
    return {"error": {"type": error_type, "message": message, "details": details or {}}}


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def handle_app_error(request: Request, exc: AppError):
        return JSONResponse(
            status_code=exc.status_code,
            content=_envelope(exc.error_type, exc.message, exc.details),
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(request: Request, exc: RequestValidationError):
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content=_envelope("validation_error", "Request failed validation", {"errors": exc.errors()}),
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_error(request: Request, exc: Exception):
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content=_envelope("internal_error", "An unexpected error occurred"),
        )
