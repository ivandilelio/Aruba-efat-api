"""High-level client for the Aruba Fatturazione Elettronica REST API.

Example
-------
    from aruba_efat import ArubaClient, Environment

    client = ArubaClient(env=Environment.DEMO)
    client.sign_in(username="user", password="secret")

    result = client.upload_invoice(data_file="<base64 XML>")
    print(result.data)
"""

from __future__ import annotations

import base64
import logging
import os
from pathlib import Path
from typing import Any, Dict, Mapping, Optional, Union
from urllib.parse import quote

import requests

from aruba_efat.constants import (
    DEFAULT_TIMEOUT,
    DEFAULT_USER_AGENT,
    ENDPOINTS,
    Environment,
)
from aruba_efat.exceptions import (
    ArubaAPIError,
    ArubaAuthError,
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

logger = logging.getLogger(__name__)

PathLike = Union[str, Path]
DirectionLike = Union[InvoiceDirection, str]
SearchFindByLike = Union[SearchFindBy, str]
NotificationFindByLike = Union[NotificationFindBy, str]


def _coerce_env(env: Union[Environment, str]) -> Environment:
    if isinstance(env, Environment):
        return env
    try:
        return Environment(env)
    except ValueError as exc:
        raise ArubaValidationError(
            f"Unknown environment {env!r}; expected 'demo' or 'prod'."
        ) from exc


def _coerce_enum(value: Any, enum_cls: type, name: str) -> Any:
    if isinstance(value, enum_cls):
        return value
    try:
        return enum_cls(value)
    except ValueError as exc:
        valid = ", ".join(repr(m.value) for m in enum_cls)
        raise ArubaValidationError(
            f"Invalid {name} {value!r}; expected one of: {valid}."
        ) from exc


class ArubaClient:
    """Client for the Aruba Fatturazione Elettronica REST API.

    Parameters
    ----------
    env:
        Environment to use (``Environment.DEMO`` or ``Environment.PROD``).
        Defaults to ``PROD``.
    timeout:
        HTTP timeout in seconds.
    session:
        Optional pre-configured :class:`requests.Session`. A new one is
        created if omitted.
    auth_url / api_url:
        Override the default endpoints, useful for testing or when the
        environment variables ``ARUBA_AUTH_URL`` / ``ARUBA_API_URL`` are
        unavailable.
    verify_ssl:
        Whether to validate TLS certificates. Defaults to ``False`` on demo
        (to mirror the reference Node.js client) and ``True`` on prod.
    """

    def __init__(
        self,
        env: Union[Environment, str] = Environment.PROD,
        *,
        timeout: float = DEFAULT_TIMEOUT,
        session: Optional[requests.Session] = None,
        auth_url: Optional[str] = None,
        api_url: Optional[str] = None,
        verify_ssl: Optional[bool] = None,
        user_agent: str = DEFAULT_USER_AGENT,
    ) -> None:
        self.env = _coerce_env(env)
        self.timeout = timeout
        self._session = session or requests.Session()
        self._owns_session = session is None

        endpoints = ENDPOINTS[self.env]
        self.auth_url = (
            auth_url or os.environ.get("ARUBA_AUTH_URL") or endpoints["auth"]
        ).rstrip("/")
        self.api_url = (
            api_url or os.environ.get("ARUBA_API_URL") or endpoints["api"]
        ).rstrip("/")

        self.verify_ssl = verify_ssl if verify_ssl is not None else (self.env == Environment.PROD)
        self.user_agent = user_agent

        self._tokens: Optional[TokenSet] = None
        self._username: Optional[str] = None

    def __enter__(self) -> "ArubaClient":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

    def close(self) -> None:
        """Close the underlying HTTP session if the client owns it."""
        if self._owns_session:
            self._session.close()

    @property
    def is_authenticated(self) -> bool:
        return self._tokens is not None

    @property
    def tokens(self) -> Optional[TokenSet]:
        return self._tokens

    @property
    def username(self) -> Optional[str]:
        return self._username

    def set_tokens(self, tokens: TokenSet, *, username: Optional[str] = None) -> None:
        """Inject previously-obtained tokens (useful for serialization)."""
        self._tokens = tokens
        if username is not None:
            self._username = username

    def sign_in(self, username: str, password: str) -> TokenSet:
        """Authenticate and store the JWT access and refresh tokens.

        Maps to ``POST /auth/signin`` with ``grant_type=password``.
        """
        if not username or not password:
            raise ArubaValidationError("username and password are required")

        payload = {
            "grant_type": "password",
            "username": username,
            "password": password,
        }
        tokens = self._auth_request(payload)
        self._tokens = tokens
        self._username = username
        return tokens

    def refresh_token(self, refresh_token: Optional[str] = None) -> TokenSet:
        """Refresh the JWT using a refresh token.

        Maps to ``POST /auth/signin`` with ``grant_type=refresh_token``.
        """
        token = refresh_token or (self._tokens.refresh_token if self._tokens else None)
        if not token:
            raise ArubaValidationError(
                "A refresh_token is required. Call sign_in() first or pass it explicitly."
            )

        payload = {"grant_type": "refresh_token", "refresh_token": token}
        tokens = self._auth_request(payload)
        self._tokens = tokens
        return tokens

    def _auth_request(self, payload: Mapping[str, str]) -> TokenSet:
        url = f"{self.auth_url}/auth/signin"
        headers = {
            "Content-Type": "application/x-www-form-urlencoded;charset=UTF-8",
            "User-Agent": self.user_agent,
        }
        try:
            response = self._session.post(
                url,
                data=dict(payload),
                headers=headers,
                timeout=self.timeout,
                verify=self.verify_ssl,
            )
        except requests.RequestException as exc:
            raise ArubaAuthError(f"Auth request failed: {exc}") from exc

        try:
            body = response.json() if response.content else {}
        except ValueError:
            body = {"raw": response.text}

        if not response.ok or "access_token" not in body:
            message = body.get("error_description") or body.get("error") or response.reason
            raise ArubaAuthError(
                f"Authentication failed: {message}",
                status_code=response.status_code,
                payload=body,
            )

        return TokenSet.from_payload(body)

    def upload_invoice(
        self,
        *,
        data_file: Optional[str] = None,
        xml_path: Optional[PathLike] = None,
        xml_bytes: Optional[bytes] = None,
        signed: bool = False,
        credential: Optional[str] = None,
        domain: Optional[str] = None,
    ) -> ApiResponse:
        """Upload an invoice XML to Aruba.

        Provide exactly one of ``data_file`` (already base64-encoded),
        ``xml_path`` (filesystem path to an XML file) or ``xml_bytes``
        (raw XML bytes).

        When ``signed=False`` the Aruba platform signs the invoice on the
        caller's behalf; ``credential`` and ``domain`` are used to pick a
        specific signing certificate if the account has more than one.
        When ``signed=True`` the caller provides an already-signed
        ``.p7m`` payload (still base64-encoded).

        Endpoint: ``POST /services/invoice/upload`` or
        ``POST /services/invoice/uploadSigned``.
        """
        payload_data = self._resolve_data_file(data_file, xml_path, xml_bytes)

        body: Dict[str, Any] = {"dataFile": payload_data}
        if signed:
            body["signed"] = True
        else:
            if credential is not None:
                body["credential"] = credential
            if domain is not None:
                body["domain"] = domain

        path = "uploadSigned" if signed else "upload"
        url = f"{self.api_url}/services/invoice/{path}"

        response = self._api_post(url, json=body)
        status = response.status_code
        try:
            data = response.json()
        except ValueError:
            data = {"raw": response.text}

        error_code = data.get("errorCode") if isinstance(data, dict) else None
        if not response.ok or (error_code and error_code != "0000"):
            raise ArubaUploadError(
                f"Upload rejected (errorCode={error_code})",
                error_code=error_code,
                error_description=(data or {}).get("errorDescription")
                if isinstance(data, dict)
                else None,
                status_code=status,
                payload=data,
            )
        return ApiResponse(success=True, status_code=status, data=data)

    @staticmethod
    def _resolve_data_file(
        data_file: Optional[str],
        xml_path: Optional[PathLike],
        xml_bytes: Optional[bytes],
    ) -> str:
        provided = [x for x in (data_file, xml_path, xml_bytes) if x is not None]
        if len(provided) != 1:
            raise ArubaValidationError(
                "Provide exactly one of data_file, xml_path or xml_bytes."
            )
        if data_file is not None:
            if not isinstance(data_file, str):
                raise ArubaValidationError("data_file must be a base64 string")
            return data_file
        if xml_path is not None:
            raw = Path(xml_path).read_bytes()
            return base64.b64encode(raw).decode("ascii")
        assert xml_bytes is not None
        if not isinstance(xml_bytes, (bytes, bytearray)):
            raise ArubaValidationError("xml_bytes must be bytes")
        return base64.b64encode(bytes(xml_bytes)).decode("ascii")

    def search_invoice(
        self,
        *,
        direction: DirectionLike,
        find_by: SearchFindByLike,
        value: str,
    ) -> ApiResponse:
        """Search an invoice by username, filename, or ID.

        Endpoint: ``GET /services/invoice/{out|in}/{findByUsername|getByFilename|<id>}``.
        """
        direction_enum = _coerce_enum(direction, InvoiceDirection, "direction")
        find_by_enum = _coerce_enum(find_by, SearchFindBy, "find_by")
        if not value:
            raise ArubaValidationError("value is required for search_invoice")

        if find_by_enum is SearchFindBy.USERNAME:
            tail = "findByUsername"
            params: Dict[str, str] = {"username": value}
        elif find_by_enum is SearchFindBy.FILENAME:
            tail = "getByFilename"
            params = {"filename": value}
        else:
            tail = quote(value, safe="")
            params = {"id": value}

        url = f"{self.api_url}/services/invoice/{direction_enum.url_segment}/{tail}"
        return self._api_get(url, params=params)

    def get_invoice_notifications(
        self,
        *,
        direction: DirectionLike,
        find_by: NotificationFindByLike,
        value: str,
    ) -> ApiResponse:
        """Retrieve notifications for an invoice.

        Endpoint:
        ``GET /services/notification/{out|in}/{getByFilename|getByInvoiceFilename|<id>}``.
        """
        direction_enum = _coerce_enum(direction, InvoiceDirection, "direction")
        find_by_enum = _coerce_enum(find_by, NotificationFindBy, "find_by")
        if not value:
            raise ArubaValidationError("value is required for get_invoice_notifications")

        if find_by_enum is NotificationFindBy.FILENAME:
            tail = "getByFilename"
            params: Dict[str, str] = {"filename": value}
        elif find_by_enum is NotificationFindBy.INVOICE_FILENAME:
            tail = "getByInvoiceFilename"
            params = {"invoiceFilename": value}
        else:
            tail = quote(value, safe="")
            params = {"id": value}

        url = (
            f"{self.api_url}/services/notification/"
            f"{direction_enum.url_segment}/{tail}"
        )
        return self._api_get(url, params=params)

    def _api_headers(self) -> Dict[str, str]:
        if not self._tokens:
            raise ArubaNotAuthenticatedError(
                "You must call sign_in() before using this endpoint."
            )
        return {
            "Authorization": f"Bearer {self._tokens.access_token}",
            "Content-Type": "application/json;charset=UTF-8",
            "Accept": "application/json",
            "User-Agent": self.user_agent,
        }

    def _api_get(self, url: str, *, params: Optional[Mapping[str, Any]] = None) -> ApiResponse:
        headers = self._api_headers()
        try:
            response = self._session.get(
                url,
                params=params,
                headers=headers,
                timeout=self.timeout,
                verify=self.verify_ssl,
            )
        except requests.RequestException as exc:
            raise ArubaAPIError(f"Request failed: {exc}") from exc
        return self._to_response(response)

    def _api_post(self, url: str, *, json: Any) -> requests.Response:
        headers = self._api_headers()
        try:
            return self._session.post(
                url,
                json=json,
                headers=headers,
                timeout=self.timeout,
                verify=self.verify_ssl,
            )
        except requests.RequestException as exc:
            raise ArubaAPIError(f"Request failed: {exc}") from exc

    @staticmethod
    def _to_response(response: requests.Response) -> ApiResponse:
        try:
            data = response.json() if response.content else None
        except ValueError:
            data = {"raw": response.text}
        if response.ok:
            return ApiResponse(success=True, status_code=response.status_code, data=data)
        return ApiResponse(
            success=False,
            status_code=response.status_code,
            data=data,
            error=response.reason or "API error",
        )
