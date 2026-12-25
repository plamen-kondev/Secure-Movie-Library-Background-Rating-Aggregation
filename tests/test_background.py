import asyncio
import socket
import threading
import time

import httpx
import pytest
import uvicorn

from app.main import app
from app.routers import movies as movies_router


@pytest.fixture
def live_server(client):
    """A real uvicorn server on a free port.

    Asking for the `client` fixture installs the fake repositories first,
    so the server never touches MariaDB. lifespan="off" skips init_db().
    """
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]

    config = uvicorn.Config(
        app, host="127.0.0.1", port=port, lifespan="off", log_level="warning"
    )
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()

    deadline = time.time() + 5
    while not server.started and time.time() < deadline:
        time.sleep(0.05)
    assert server.started, "test server did not start"

    yield f"http://127.0.0.1:{port}"

    server.should_exit = True
    thread.join(timeout=5)


def test_post_returns_before_the_lookup_finishes(live_server, admin_headers, monkeypatch):
    finished = []

    async def slow_enrich(movie_id, title, release_year):
        await asyncio.sleep(1.5)  # pretend OMDb is slow
        finished.append(movie_id)

    monkeypatch.setattr(movies_router, "enrich_movie", slow_enrich)

    response = httpx.post(
        f"{live_server}/movies",
        json={"title": "Inception"},
        headers=admin_headers,
        trust_env=False,  # ignore any proxy settings for localhost
    )

    assert response.status_code == 201
    assert response.json()["enrichment_status"] == "PENDING"
    assert finished == [], "POST waited for the rating lookup to finish"

    deadline = time.time() + 5
    while not finished and time.time() < deadline:
        time.sleep(0.1)
    assert finished == [response.json()["id"]]  # it does finish, later