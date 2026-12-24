import os

# These must be set before the app reads its settings.
os.environ["JWT_SECRET"] = "test-secret-" + "x" * 40
os.environ.setdefault("DB_PASSWORD", "unused-in-tests")
os.environ["OMDB_API_KEY"] = "test-key"

import pytest
from fastapi.testclient import TestClient

from app.dependencies import get_user_repo
from app.enums import Role
from app.main import app
from app.routers import movies as movies_router
from app.security import create_access_token, hash_password
from tests.fakes import FakeMovieRepository, FakeUserRepository

PASSWORD = "correct-horse-battery"


@pytest.fixture
def movie_repo():
    return FakeMovieRepository()


@pytest.fixture
def user_repo():
    return FakeUserRepository()


@pytest.fixture
def enriched(monkeypatch):
    """Replaces the real background lookup and records how it was called."""
    calls = []

    async def fake_enrich(movie_id, title, release_year):
        calls.append((movie_id, title, release_year))

    monkeypatch.setattr(movies_router, "enrich_movie", fake_enrich)
    return calls


@pytest.fixture
def client(movie_repo, user_repo, enriched):
    app.dependency_overrides[movies_router.get_movie_repo] = lambda: movie_repo
    app.dependency_overrides[get_user_repo] = lambda: user_repo
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def make_user(user_repo):
    def make(username, role):
        row = user_repo.create(username, hash_password(PASSWORD), role.value)
        token = create_access_token(row["id"], role.value)
        return {"Authorization": f"Bearer {token}"}

    return make


@pytest.fixture
def admin_headers(make_user):
    return make_user("admin", Role.ADMIN)


@pytest.fixture
def user_headers(make_user):
    return make_user("alice", Role.USER)
