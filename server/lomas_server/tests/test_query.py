import httpx2
import pytest
from returns.result import Failure, Success

from lomas_server.utils.query import parse_if_ok, recover_if_410

REQUEST = httpx2.Request("POST", "http://lomas/users")


@pytest.mark.parametrize(
    ("response", "expected"),
    [
        (
            httpx2.Response(400, json={"message": "Email taken."}, request=REQUEST),
            "400 Bad Request: Email taken.",
        ),
        (httpx2.Response(403, json={"detail": "Not admin."}, request=REQUEST), "403 Forbidden: Not admin."),
        (httpx2.Response(502, text="bad gateway", request=REQUEST), "502 Bad Gateway: bad gateway"),
    ],
)
def test_parse_if_ok_shows_server_error(response: httpx2.Response, expected: str) -> None:
    match parse_if_ok(response):
        case Failure(e):
            assert isinstance(e, httpx2.HTTPStatusError)
            assert str(e) == expected
        case other:
            pytest.fail(f"Expected a failure, got {other}")


def test_parse_if_ok_success() -> None:
    assert parse_if_ok(httpx2.Response(200, json={"a": 1}, request=REQUEST)) == Success({"a": 1})
    assert parse_if_ok(httpx2.Response(204, request=REQUEST)) == Success(None)


def test_recover_if_410_still_matches() -> None:
    gone = parse_if_ok(httpx2.Response(410, json={"message": "Gone."}, request=REQUEST))
    assert gone.lash(lambda e: recover_if_410(e, default=False)) == Success(False)
