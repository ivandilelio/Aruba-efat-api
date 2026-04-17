"""Tests for invoice upload and search."""

from __future__ import annotations

import base64

import pytest
import responses

from aruba_efat import (
    ArubaClient,
    Environment,
    InvoiceDirection,
    SearchFindBy,
    TokenSet,
)
from aruba_efat.exceptions import (
    ArubaNotAuthenticatedError,
    ArubaUploadError,
    ArubaValidationError,
)


API = "https://demows.fatturazioneelettronica.aruba.it"


def _authenticated_client() -> ArubaClient:
    client = ArubaClient(env=Environment.DEMO)
    client.set_tokens(TokenSet(access_token="jwt", refresh_token="ref"), username="me")
    return client


@responses.activate
def test_upload_invoice_success_with_xml_bytes():
    responses.add(
        responses.POST,
        f"{API}/services/invoice/upload",
        json={"errorCode": "0000", "uploadFileName": "IT123_00001.xml"},
        status=200,
    )

    client = _authenticated_client()
    xml = b"<?xml version='1.0'?><FatturaElettronica/>"
    result = client.upload_invoice(xml_bytes=xml)

    assert result.success
    assert result.data["uploadFileName"] == "IT123_00001.xml"

    call = responses.calls[0]
    assert call.request.headers["Authorization"] == "Bearer jwt"
    assert call.request.headers["Content-Type"].startswith("application/json")

    import json as _json

    sent = _json.loads(call.request.body)
    assert sent["dataFile"] == base64.b64encode(xml).decode("ascii")
    assert "signed" not in sent


@responses.activate
def test_upload_invoice_signed_uses_different_path():
    responses.add(
        responses.POST,
        f"{API}/services/invoice/uploadSigned",
        json={"errorCode": "0000", "uploadFileName": "X.xml.p7m"},
        status=200,
    )

    client = _authenticated_client()
    result = client.upload_invoice(data_file="Zm9v", signed=True)

    assert result.success
    assert responses.calls[0].request.url.endswith("/services/invoice/uploadSigned")


@responses.activate
def test_upload_invoice_business_error_raised_as_upload_error():
    responses.add(
        responses.POST,
        f"{API}/services/invoice/upload",
        json={
            "errorCode": "1002",
            "errorDescription": "Credential not found",
        },
        status=200,
    )

    client = _authenticated_client()
    with pytest.raises(ArubaUploadError) as excinfo:
        client.upload_invoice(data_file="Zm9v")

    assert excinfo.value.error_code == "1002"
    assert excinfo.value.error_description == "Credential not found"


def test_upload_invoice_requires_exactly_one_source():
    client = _authenticated_client()
    with pytest.raises(ArubaValidationError):
        client.upload_invoice()
    with pytest.raises(ArubaValidationError):
        client.upload_invoice(data_file="x", xml_bytes=b"y")


def test_upload_invoice_requires_authentication():
    client = ArubaClient(env=Environment.DEMO)
    with pytest.raises(ArubaNotAuthenticatedError):
        client.upload_invoice(data_file="Zm9v")


def test_upload_invoice_from_path(tmp_path):
    xml = b"<?xml version='1.0'?><FatturaElettronica/>"
    p = tmp_path / "invoice.xml"
    p.write_bytes(xml)

    responses.start()
    try:
        responses.add(
            responses.POST,
            f"{API}/services/invoice/upload",
            json={"errorCode": "0000"},
            status=200,
        )
        client = _authenticated_client()
        result = client.upload_invoice(xml_path=p)
        assert result.success
    finally:
        responses.stop()
        responses.reset()


@responses.activate
def test_search_invoice_by_username_sent():
    responses.add(
        responses.GET,
        f"{API}/services/invoice/out/findByUsername",
        json={"invoices": []},
        status=200,
    )

    client = _authenticated_client()
    result = client.search_invoice(
        direction=InvoiceDirection.SENT,
        find_by=SearchFindBy.USERNAME,
        value="alice",
    )

    assert result.success
    assert "username=alice" in responses.calls[0].request.url


@responses.activate
def test_search_invoice_by_filename_received():
    responses.add(
        responses.GET,
        f"{API}/services/invoice/in/getByFilename",
        json={"invoice": {}},
        status=200,
    )

    client = _authenticated_client()
    result = client.search_invoice(
        direction="received",
        find_by="filename",
        value="IT00000000000_00001.xml",
    )

    assert result.success
    assert "/services/invoice/in/getByFilename" in responses.calls[0].request.url


@responses.activate
def test_search_invoice_by_id():
    responses.add(
        responses.GET,
        f"{API}/services/invoice/out/42",
        json={"invoice": {"id": "42"}},
        status=200,
    )

    client = _authenticated_client()
    result = client.search_invoice(
        direction=InvoiceDirection.SENT,
        find_by=SearchFindBy.ID,
        value="42",
    )
    assert result.success
    assert responses.calls[0].request.url.startswith(f"{API}/services/invoice/out/42")


def test_search_invoice_invalid_direction():
    client = _authenticated_client()
    with pytest.raises(ArubaValidationError):
        client.search_invoice(direction="sideways", find_by="username", value="x")


def test_search_invoice_invalid_find_by():
    client = _authenticated_client()
    with pytest.raises(ArubaValidationError):
        client.search_invoice(direction="sent", find_by="vatnumber", value="x")
