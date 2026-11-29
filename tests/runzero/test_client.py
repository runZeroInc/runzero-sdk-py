import json
from unittest.mock import Mock, patch
from uuid import UUID

import pytest
from pydantic import BaseModel, Field

from runzero.api.admin import OrgsAdmin
from runzero.client import Client
from runzero.client.errors import ConnError
from runzero.types import ScanOptions, ScanTemplate, ScanTemplateOptions


def test_client_init_and_defaults():
    """
    This test demonstrates getting one or more sites
    """
    c = Client()
    assert c.server_url == "https://console.runzero.com"
    assert c.timeout == 180

    with pytest.raises(ValueError):
        Client(timeout_seconds=0)

    with pytest.raises(ValueError):
        Client(timeout_seconds=-1)

    with pytest.raises(ValueError):
        Client(server_url="http://insecure.local")


class AliasedModel(BaseModel):
    value: str = Field(alias="aliased-value")


@pytest.mark.parametrize(
    ("data", "key"),
    [
        (ScanOptions(targets="example", scan_name="scan"), "scan-name"),
        (
            ScanTemplateOptions(name="template", organization_id=UUID(int=0), global_=False, acl={}),
            "global",
        ),
        (ScanTemplate(id=UUID(int=0), organization_id=UUID(int=0), global_=False, acl={}), "global"),
        (AliasedModel(**{"aliased-value": "value"}), "value"),
    ],
)
def test_client_execute_serialization(data, key):
    client = Client(account_key="test")
    response = Mock(rate_limit_information=None)
    with patch("runzero.client.client.Request") as request:
        request.return_value.execute.return_value = response
        client.execute("POST", "endpoint", data=data)

    body = json.loads(request.call_args.kwargs["data"])
    assert key in body
    if isinstance(data, AliasedModel):
        assert "aliased-value" not in body


def test_client_oauth_login_parses_response():
    response = Mock()
    response.json.return_value = {
        "access_token": "test-token",
        "token_type": "bearer",
        "expires_in": 3600,
        "extra": {"nested": "value"},
    }
    with patch("runzero.client.client.requests.post", return_value=response):
        client = Client()
        client.oauth_login("client", "secret")

    assert client.oauth_active
    assert not client.oauth_token_is_expired
    response.json.assert_called_once_with()


@pytest.mark.integration_test
def test_client_connection_server_missing(integration_config):
    """
    This test ensures we can use the client id and secret to retrieve a valid OAuth token and use that OAuth token
    for both account and organization scope APIs
    """
    with pytest.raises(ConnError):
        c = Client(
            account_key=integration_config.account_token,
            server_url="https://its.not.there.local:8888",
            timeout_seconds=1,
        )
        OrgsAdmin(client=c).get_all()
