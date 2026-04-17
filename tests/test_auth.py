"""Tests for authentication flow."""

from __future__ import annotations

import pytest
import responses

from aruba_efat import ArubaClient, Environment
from aruba_efat.exceptions import ArubaAuthError, ArubaValidationError


DEMO_AUTH = "https://demoauth.fatturazioneelettronica.aruba.it/auth/signin"


@responses.activate
def test_sign_in_success_stores_tokens():
    responses.add(
        responses.POST,
        DEMO_AUTH,
        json={
            "access_token": "jwt-token",
            "refresh_token": "refresh-token",
            "token_type": "bearer",
            "expires_in": 3600,
        },
        status=200,
    )

    client = ArubaClient(env=Environment.DEMO)
    tokens = client.sign_in(username="alice", password="secret")

    assert tokens.access_token == "jwt-token"
    assert tokens.refresh_token == "refresh-token"
    assert client.is_authenticated
    assert client.username == "alice"

    body = responses.calls[0].request.body
    assert "grant_type=password" in body
    assert "username=alice" in body
    assert "password=secret" in body


@responses.activate
def test_sign_in_failure_raises_auth_error():
    responses.add(
        responses.POST,
        DEMO_AUTH,
        json={"error": "invalid_grant", "error_description": "Bad credentials"},
        status=401,
    )

    client = ArubaClient(env=Environment.DEMO)
    with pytest.raises(ArubaAuthError) as excinfo:
        client.sign_in(username="alice", password="wrong")

    assert excinfo.value.status_code == 401
    assert "Bad credentials" in str(excinfo.value)
    assert not client.is_authenticated


def test_sign_in_requires_credentials():
    client = ArubaClient(env=Environment.DEMO)
    with pytest.raises(ArubaValidationError):
        client.sign_in(username="", password="x")
    with pytest.raises(ArubaValidationError):
        client.sign_in(username="x", password="")


@responses.activate
def test_refresh_token_uses_stored_refresh_token():
    responses.add(
        responses.POST,
        DEMO_AUTH,
        json={"access_token": "a1", "refresh_token": "r1"},
        status=200,
    )
    responses.add(
        responses.POST,
        DEMO_AUTH,
        json={"access_token": "a2", "refresh_token": "r2"},
        status=200,
    )

    client = ArubaClient(env=Environment.DEMO)
    client.sign_in(username="u", password="p")
    tokens = client.refresh_token()

    assert tokens.access_token == "a2"
    refresh_body = responses.calls[1].request.body
    assert "grant_type=refresh_token" in refresh_body
    assert "refresh_token=r1" in refresh_body


def test_refresh_token_requires_value():
    client = ArubaClient(env=Environment.DEMO)
    with pytest.raises(ArubaValidationError):
        client.refresh_token()


def test_prod_default_endpoints():
    client = ArubaClient()
    assert client.env is Environment.PROD
    assert client.auth_url == "https://auth.fatturazioneelettronica.aruba.it"
    assert client.api_url == "https://ws.fatturazioneelettronica.aruba.it"


def test_demo_endpoints():
    client = ArubaClient(env="demo")
    assert client.auth_url == "https://demoauth.fatturazioneelettronica.aruba.it"
    assert client.api_url == "https://demows.fatturazioneelettronica.aruba.it"


def test_custom_endpoint_override():
    client = ArubaClient(
        env=Environment.DEMO,
        auth_url="https://example.test/auth",
        api_url="https://example.test/api",
    )
    assert client.auth_url == "https://example.test/auth"
    assert client.api_url == "https://example.test/api"


def test_invalid_environment():
    with pytest.raises(ArubaValidationError):
        ArubaClient(env="staging")
