import asyncio
from decimal import Decimal

import pytest

from app.enums import EnrichmentStatus
from app.services import enrichment
from app.services.omdb import RatingLookupError

@pytest.fixture
def saved(monkeypatch):
    calls = []
    monkeypatch.setattr(enrichment, "save_result", lambda *args: calls.append(args))
    return calls


def fetch_returns(monkeypatch, value):
    async def fake(title, year=None):
        return value

    monkeypatch.setattr(enrichment, "fetch_rating", fake)


def fetch_raises(monkeypatch, error):
    async def fake(title, year=None):
        raise error

    monkeypatch.setattr(enrichment, "fetch_rating", fake)


def run(year=2010):
    asyncio.run(enrichment.enrich_movie(7, "Inception", year))


def test_found_rating_completes_the_movie(monkeypatch, saved):
    fetch_returns(monkeypatch, Decimal("8.8"))
    run()
    assert saved == [(7, Decimal("8.8"), EnrichmentStatus.COMPLETED)]


def test_unknown_movie_is_marked_not_found(monkeypatch, saved):
    fetch_returns(monkeypatch, None)
    run()
    assert saved == [(7, None, EnrichmentStatus.NOT_FOUND)]


@pytest.mark.parametrize(
    "error",
    [
        RatingLookupError("OMDb is down"), 
        ValueError("a bug nobody expected"),
    ],
)
def test_any_failure_marks_the_movie_failed(monkeypatch, saved, error):
    fetch_raises(monkeypatch, error)
    run()
    assert saved == [(7, None, EnrichmentStatus.FAILED)]


def test_title_and_year_are_passed_to_the_lookup(monkeypatch, saved):
    seen = []

    async def fake(title, year=None):
        seen.append((title, year))
        return None

    monkeypatch.setattr(enrichment, "fetch_rating", fake)
    run(year=2010)
    assert seen == [("Inception", 2010)]


def test_failure_to_save_does_not_crash_the_task(monkeypatch, caplog):
    fetch_returns(monkeypatch, Decimal("8.8"))

    def broken_save(*args):
        raise RuntimeError("database went away")

    monkeypatch.setattr(enrichment, "save_result", broken_save)
    run()  # must not raise
    assert "Could not save enrichment result" in caplog.text
