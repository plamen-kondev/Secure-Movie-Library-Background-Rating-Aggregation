import logging

from starlette.concurrency import run_in_threadpool

from app.database import connect
from app.enums import EnrichmentStatus
from app.repositories.movies import MovieRepository
from app.services.omdb import RatingLookupError, fetch_rating

logger = logging.getLogger(__name__)


def save_result(movie_id, rating, status):
    conn = connect()
    try:
        repo = MovieRepository(conn)
        if status == EnrichmentStatus.COMPLETED:
            repo.complete_enrichment(movie_id, rating)
        else:
            repo.set_enrichment_status(movie_id, status.value)
    finally:
        conn.close()


async def enrich_movie(movie_id, title, release_year):
    rating = None
    try:
        rating = await fetch_rating(title, release_year)
    except RatingLookupError as exc:
        logger.warning("Rating lookup failed for movie %s: %s", movie_id, exc)
        status = EnrichmentStatus.FAILED
    except Exception:
        logger.exception("Unexpected error during rating lookup for movie %s", movie_id)
        status = EnrichmentStatus.FAILED
    else:
        if rating is None:
            status = EnrichmentStatus.NOT_FOUND
        else:
            status = EnrichmentStatus.COMPLETED

    try:
        await run_in_threadpool(save_result, movie_id, rating, status)
    except Exception:
        logger.exception("Could not save enrichment result for movie %s", movie_id)