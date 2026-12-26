from decimal import Decimal
from pathlib import Path

import pymysql
import pytest
from dotenv import dotenv_values
from pymysql.cursors import DictCursor

from app.repositories.movies import MovieRepository

ROOT = Path(__file__).resolve().parent.parent
TEST_DB = "movie_library_test"  # hard-coded on purpose: never the real database


@pytest.fixture
def repo():
    """A MovieRepository on an empty test database, or skip if there is none."""
    env = dotenv_values(ROOT / ".env")
    try:
        conn = pymysql.connect(
            host=env.get("DB_HOST") or "localhost",
            port=int(env.get("DB_PORT") or 3306),
            user=env["DB_USER"],
            password=env["DB_PASSWORD"],
            database=TEST_DB,
            charset="utf8mb4",
            cursorclass=DictCursor,
            autocommit=True,
            connect_timeout=2,
        )
    except (KeyError, OSError, pymysql.MySQLError) as exc:
        pytest.skip(f"test database not available: {type(exc).__name__}")

    schema = (ROOT / "sql" / "schema.sql").read_text(encoding="utf-8")
    with conn.cursor() as cur:
        for statement in schema.split(";"):
            if statement.strip():
                cur.execute(statement)
        cur.execute("TRUNCATE TABLE movies")  # every test starts empty

    yield MovieRepository(conn)
    conn.close()


def titles(rows):
    return [row["title"] for row in rows]


def test_movies_without_a_rating_sort_last(repo):
    repo.create("Unrated", None, None)
    low = repo.create("Low", None, None)["id"]
    high = repo.create("High", None, None)["id"]
    repo.update(low, {"rating": Decimal("5.0")})
    repo.update(high, {"rating": Decimal("9.0")})

    asc = repo.list_movies(None, "rating", "asc", 50, 0)
    desc = repo.list_movies(None, "rating", "desc", 50, 0)
    assert titles(asc) == ["Low", "High", "Unrated"]
    assert titles(desc) == ["High", "Low", "Unrated"]


def test_enrichment_fills_an_empty_rating(repo):
    movie_id = repo.create("Inception", None, None)["id"]
    repo.complete_enrichment(movie_id, Decimal("8.8"))

    movie = repo.get(movie_id)
    assert movie["rating"] == Decimal("8.8")
    assert movie["enrichment_status"] == "COMPLETED"


def test_enrichment_never_overwrites_a_manual_rating(repo):
    movie_id = repo.create("Inception", None, None)["id"]
    repo.update(movie_id, {"rating": Decimal("9.9")})
    repo.complete_enrichment(movie_id, Decimal("7.2"))

    movie = repo.get(movie_id)
    assert movie["rating"] == Decimal("9.9")
    assert movie["enrichment_status"] == "COMPLETED"


def test_title_filter_is_data_not_sql(repo):
    repo.create("Inception", None, None)
    assert not repo.list_movies("' OR '1'='1", "id", "asc", 50, 0)
    assert titles(repo.list_movies("Inception", "id", "asc", 50, 0)) == ["Inception"]


def test_database_rejects_an_impossible_rating(repo):
    movie_id = repo.create("Inception", None, None)["id"]
    with pytest.raises(pymysql.MySQLError):
        repo.update(movie_id, {"rating": Decimal("11.0")})
