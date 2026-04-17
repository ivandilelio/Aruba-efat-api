"""Python client for Aruba Fatturazione Elettronica REST API.

Official docs: https://fatturazioneelettronica.aruba.it/apidoc/docs.html
"""

from aruba_efat.client import ArubaClient
from aruba_efat.constants import Environment
from aruba_efat.exceptions import (
    ArubaAPIError,
    ArubaAuthError,
    ArubaError,
    ArubaNotAuthenticatedError,
    ArubaUploadError,
    ArubaValidationError,
)
from aruba_efat.models import (
    ApiResponse,
    InvoiceDirection,
    NotificationFindBy,
    SearchFindBy,
    TokenSet,
)

__version__ = "0.1.0"

__all__ = [
    "ApiResponse",
    "ArubaAPIError",
    "ArubaAuthError",
    "ArubaClient",
    "ArubaError",
    "ArubaNotAuthenticatedError",
    "ArubaUploadError",
    "ArubaValidationError",
    "Environment",
    "InvoiceDirection",
    "NotificationFindBy",
    "SearchFindBy",
    "TokenSet",
    "__version__",
]
