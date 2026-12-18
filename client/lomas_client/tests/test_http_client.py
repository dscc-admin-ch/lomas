from unittest.mock import MagicMock

import pytest
import requests
from authlib.integrations.requests_client import OAuthError
from authlib.oauth2.base import OAuth2Error
from pydantic import HttpUrl

from lomas_client.http_client import LomasHttpClient
from lomas_core.models.constants import JobResultStatus
from lomas_core.models.requests import LomasRequestModel
from lomas_core.models.responses import Job


def http_client_without_init(session: MagicMock) -> LomasHttpClient:
    """A LomasHttpClient that skips the token fetch of __init__."""
    client = LomasHttpClient.__new__(LomasHttpClient)
    client.config = MagicMock(app_url=HttpUrl("http://lomas"), user_name="user")
    client.headers = {}
    client._oauth2_session = session
    client._authorize = MagicMock()
    return client


REFRESH_ERRORS = [
    OAuth2Error(error="invalid_grant"),
    OAuthError(error="invalid_request"),
    # dex answers 500 when it cannot link the token to an existing user
    requests.HTTPError("500 Server Error"),
]


@pytest.mark.parametrize("error", REFRESH_ERRORS)
def test_post_authorizes_again_on_refresh_error(error: Exception) -> None:
    ok = MagicMock()
    session = MagicMock()
    session.post.side_effect = [error, ok]
    client = http_client_without_init(session)

    assert client.post("endpoint", LomasRequestModel(dataset_name="ds")) is ok
    client._authorize.assert_called_once()


@pytest.mark.parametrize("error", REFRESH_ERRORS)
def test_wait_for_job_authorizes_again_on_refresh_error(error: Exception) -> None:
    done = MagicMock()
    job = Job(requested_by="user", dataset_name="ds", query=None, status=JobResultStatus.COMPLETE)
    done.json.return_value = job.model_dump(mode="json")
    session = MagicMock()
    session.get.side_effect = [error, done]
    client = http_client_without_init(session)

    assert client.wait_for_job(str(job.uid)) == job
    client._authorize.assert_called_once()
