import asyncio
from decimal import Decimal

import httpx
import pytest

from app.config import get_settings
from app.services import omdb
from app.services.omdb import RatingLookupError, fetch_rating

REAL_CLIENT = httpx.AsyncClient


def fake_omdb(monkeypatch, handler):
    """Make fetch_rating talk to `handler` instead of the real internet."""

    def factory(*args, **kwargs):
        kwargs["transport"] = httpx.MockTransport(handler)
        return REAL_CLIENT(*args, **kwargs)

    monkeypatch.setattr(omdb.httpx, "AsyncClient", factory)


def reply(monkeypatch, *, json=None, text=None, status=200):
    def handler(request):
        if json is not None:
            return httpx.Response(status, json=json)
        return httpx.Response(status, text=text or "")

    fake_omdb(monkeypatch, handler)


def lookup():
    return asyncio.run(fetch_rating("Inception", 2010))


def test_returns_the_rating(monkeypatch):
    reply(monkeypatch, json={"Response": "True", "imdbRating": "8.8"})
    assert lookup() == Decimal("8.8")


def test_unknown_movie_gives_none(monkeypatch):
    reply(monkeypatch, json={"Response": "False", "Error": "Movie not found!"})
    assert lookup() is None


def test_na_rating_gives_none(monkeypatch):
    reply(monkeypatch, json={"Response": "True", "imdbRating": "N/A"})
    assert lookup() is None


@pytest.mark.parametrize(
    "kwargs",
    [
        {"status": 503, "text": "Service Unavailable"},                   # server down
        {"text": "<html>not json</html>"},                               # garbage body
        {"json": {"Response": "False", "Error": "Invalid API key!"}},    # bad key
        {"json": {"Response": "True", "imdbRating": "11.5"}},            # impossible rating
    ],
)
def test_bad_replies_raise_lookup_error(monkeypatch, kwargs):
    reply(monkeypatch, **kwargs)
    with pytest.raises(RatingLookupError):
        lookup()


def test_timeout_raises_lookup_error(monkeypatch):
    def handler(request):
        raise httpx.ReadTimeout("too slow", request=request)

    fake_omdb(monkeypatch, handler)
    with pytest.raises(RatingLookupError):
        lookup()


def test_error_message_never_contains_the_api_key(monkeypatch):
    key = get_settings().omdb_api_key
    assert key  # conftest sets one, otherwise this test proves nothing

    def handler(request):
        raise httpx.ConnectError(f"cannot reach {request.url}", request=request)

    fake_omdb(monkeypatch, handler)
    with pytest.raises(RatingLookupError) as caught:
        lookup()
    assert key not in str(caught.value)
