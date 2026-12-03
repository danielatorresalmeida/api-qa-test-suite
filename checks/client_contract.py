"""Offline contract checks: all HTTP calls are replaced with mocks."""
from unittest.mock import Mock

import pytest

from utils import api_client


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(api_client, "config", {
        "base_url": "https://example.invalid/api/",
        "auth_token": "synthetic-token",
        "extra_headers": {"x-api-key": "synthetic-key"},
    })
    return api_client.APIClient()


@pytest.mark.parametrize("method,kwargs,expected", [
    ("get", {"params": {"page": 2}}, {"params": {"page": 2}}),
    ("post", {"json": {"name": "Fixture"}}, {"json": {"name": "Fixture"}}),
    ("put", {"json": {"name": "Fixture"}}, {"json": {"name": "Fixture"}}),
    ("patch", {"json": {"name": "Fixture"}}, {"json": {"name": "Fixture"}}),
    ("delete", {}, {}),
])
def test_request_contract(monkeypatch, client, method, kwargs, expected):
    response = Mock(status_code=302, headers={"Location": "https://other.invalid"})
    request = Mock(return_value=response)
    monkeypatch.setattr(api_client.requests, method, request)
    assert getattr(client, method)("/users/1", **kwargs) is response
    request.assert_called_once_with(
        "https://example.invalid/api/users/1",
        headers={"Content-Type": "application/json",
                 "Authorization": "Bearer synthetic-token",
                 "x-api-key": "synthetic-key"},
        timeout=30, allow_redirects=False, **expected,
    )


def test_explicit_base_url_and_token(monkeypatch, client):
    custom = api_client.APIClient(base_url="https://custom.invalid/v1/", token="override")
    assert custom.url("users") == "https://custom.invalid/v1/users"
    assert custom.headers["Authorization"] == "Bearer override"
    assert client.headers["Authorization"] == "Bearer synthetic-token"


def test_transport_exception_is_not_reported_as_success(monkeypatch, client):
    request = Mock(side_effect=api_client.requests.Timeout("synthetic timeout"))
    monkeypatch.setattr(api_client.requests, "get", request)
    with pytest.raises(api_client.requests.Timeout):
        client.get("users")
    assert request.call_count == 1


def test_without_credentials(monkeypatch):
    monkeypatch.setattr(api_client, "config", {"base_url": "https://example.invalid"})
    assert api_client.APIClient().headers == {"Content-Type": "application/json"}
