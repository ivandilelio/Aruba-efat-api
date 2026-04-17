"""Tests for invoice notifications endpoints."""

from __future__ import annotations

import pytest
import responses

from aruba_efat import (
    ArubaClient,
    Environment,
    InvoiceDirection,
    NotificationFindBy,
    TokenSet,
)
from aruba_efat.exceptions import ArubaValidationError

API = "https://demows.fatturazioneelettronica.aruba.it"


def _client() -> ArubaClient:
    c = ArubaClient(env=Environment.DEMO)
    c.set_tokens(TokenSet(access_token="jwt"))
    return c


@responses.activate
def test_notifications_by_filename_sent():
    responses.add(
        responses.GET,
        f"{API}/services/notification/out/getByFilename",
        json={"notifications": []},
        status=200,
    )
    result = _client().get_invoice_notifications(
        direction=InvoiceDirection.SENT,
        find_by=NotificationFindBy.FILENAME,
        value="IT_00001_RC_001.xml",
    )
    assert result.success
    assert "filename=IT_00001_RC_001.xml" in responses.calls[0].request.url


@responses.activate
def test_notifications_by_invoice_filename_received():
    responses.add(
        responses.GET,
        f"{API}/services/notification/in/getByInvoiceFilename",
        json={"notifications": []},
        status=200,
    )
    result = _client().get_invoice_notifications(
        direction="received",
        find_by="invoiceFilename",
        value="IT_00001.xml",
    )
    assert result.success
    assert (
        "/services/notification/in/getByInvoiceFilename"
        in responses.calls[0].request.url
    )


@responses.activate
def test_notifications_by_id_returns_failure_when_not_ok():
    responses.add(
        responses.GET,
        f"{API}/services/notification/out/77",
        json={"error": "not found"},
        status=404,
    )
    result = _client().get_invoice_notifications(
        direction=InvoiceDirection.SENT,
        find_by=NotificationFindBy.ID,
        value="77",
    )
    assert not result.success
    assert result.status_code == 404


def test_notifications_rejects_invalid_find_by():
    with pytest.raises(ArubaValidationError):
        _client().get_invoice_notifications(
            direction="sent", find_by="bogus", value="x"
        )
