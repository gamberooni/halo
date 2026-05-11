from __future__ import annotations


class HaloError(Exception):
    """Base exception for all domain errors in the Halo application."""

    http_status: int = 500
    code: str = "INTERNAL_ERROR"

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class NotFoundError(HaloError):
    """Raised when a requested resource does not exist."""

    http_status = 404
    code = "NOT_FOUND"


class ConflictError(HaloError):
    """Raised when an operation conflicts with current resource state (e.g. scheduling overlap)."""

    http_status = 409
    code = "CONFLICT"


class DuplicateError(HaloError):
    """Raised when a unique-constraint violation occurs (e.g. duplicate name or email)."""

    http_status = 409
    code = "CONFLICT"


class ForbiddenError(HaloError):
    """Raised when the caller lacks permission to perform the operation."""

    http_status = 403
    code = "FORBIDDEN"


class BadRequestError(HaloError):
    """Raised for invalid input or violated business rules."""

    http_status = 400
    code = "BAD_REQUEST"


class ServiceUnavailableError(HaloError):
    """Raised when a required external service is not configured or unavailable."""

    http_status = 503
    code = "SERVICE_UNAVAILABLE"
