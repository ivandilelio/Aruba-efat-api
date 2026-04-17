"""Exceptions raised by the Aruba Fatturazione Elettronica client."""

from __future__ import annotations

from typing import Any, Optional


class ArubaError(Exception):
    """Base class for all errors raised by this library."""


class ArubaValidationError(ArubaError, ValueError):
    """Raised when the caller passes invalid arguments to a method."""


class ArubaAPIError(ArubaError):
    """Raised when the remote API returns a non-success HTTP response."""

    def __init__(
        self,
        message: str,
        *,
        status_code: Optional[int] = None,
        payload: Optional[Any] = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.payload = payload


class ArubaAuthError(ArubaAPIError):
    """Raised when authentication (signIn / refreshToken) fails."""


class ArubaUploadError(ArubaAPIError):
    """Raised when an invoice upload is rejected by Aruba (errorCode != 0000)."""

    def __init__(
        self,
        message: str,
        *,
        error_code: Optional[str] = None,
        error_description: Optional[str] = None,
        status_code: Optional[int] = None,
        payload: Optional[Any] = None,
    ) -> None:
        super().__init__(message, status_code=status_code, payload=payload)
        self.error_code = error_code
        self.error_description = error_description


class ArubaNotAuthenticatedError(ArubaError):
    """Raised when an authenticated endpoint is called before sign_in()."""
