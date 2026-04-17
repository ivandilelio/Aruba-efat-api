"""Data models used across the library."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, Optional


class InvoiceDirection(str, Enum):
    """Direction of an invoice search.

    * ``SENT`` maps to the remote path ``out`` (invoices sent by the user).
    * ``RECEIVED`` maps to the remote path ``in`` (invoices received by the user).
    """

    SENT = "sent"
    RECEIVED = "received"

    @property
    def url_segment(self) -> str:
        return {"sent": "out", "received": "in"}[self.value]


class SearchFindBy(str, Enum):
    """Criteria for searching invoices."""

    USERNAME = "username"
    FILENAME = "filename"
    ID = "id"


class NotificationFindBy(str, Enum):
    """Criteria for searching notifications."""

    FILENAME = "filename"
    INVOICE_FILENAME = "invoiceFilename"
    ID = "id"


@dataclass
class TokenSet:
    """OAuth-like tokens returned by the ``/auth/signin`` endpoint."""

    access_token: str
    refresh_token: Optional[str] = None
    token_type: Optional[str] = None
    expires_in: Optional[int] = None
    raw: Dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_payload(cls, payload: Dict[str, Any]) -> "TokenSet":
        return cls(
            access_token=payload["access_token"],
            refresh_token=payload.get("refresh_token"),
            token_type=payload.get("token_type"),
            expires_in=payload.get("expires_in"),
            raw=dict(payload),
        )


@dataclass
class ApiResponse:
    """Uniform response wrapper returned by non-auth API methods."""

    success: bool
    status_code: int
    data: Any = None
    error: Optional[str] = None

    def __bool__(self) -> bool:
        return self.success
