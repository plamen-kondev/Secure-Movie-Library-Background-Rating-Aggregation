import pytest


def create(client, headers):
    return client.post("/movies", json={"title": "Inception"}, headers=headers)


@pytest.mark.parametrize(
    "method,url",
    [
        ("get", "/movies"),
        ("get", "/movies/1"),
        ("post", "/movies"),
        ("patch", "/movies/1"),
        ("delete", "/movies/1"),
    ],
)
def test_every_movie_endpoint_requires_login(client, method, url):
    response = client.request(method, url)
    assert response.status_code == 401


def test_user_can_read_movies(client, admin_headers, user_headers):
    movie_id = create(client, admin_headers).json()["id"]
    assert client.get("/movies", headers=user_headers).status_code == 200
    assert client.get(f"/movies/{movie_id}", headers=user_headers).status_code == 200


def test_user_cannot_write_movies(client, admin_headers, user_headers):
    movie_id = create(client, admin_headers).json()["id"]
    responses = [
        client.post("/movies", json={"title": "X"}, headers=user_headers),
        client.patch(f"/movies/{movie_id}", json={"title": "Y"}, headers=user_headers),
        client.delete(f"/movies/{movie_id}", headers=user_headers),
    ]
    for response in responses:
        assert response.status_code == 403
        assert response.json()["error"]["code"] == "forbidden"

    # the rejected calls changed nothing
    still_there = client.get(f"/movies/{movie_id}", headers=admin_headers)
    assert still_there.json()["title"] == "Inception"


def test_admin_can_update_and_delete(client, admin_headers):
    movie_id = create(client, admin_headers).json()["id"]

    updated = client.patch(f"/movies/{movie_id}", json={"rating": 8.8}, headers=admin_headers)
    assert updated.status_code == 200
    assert updated.json()["rating"] == 8.8

    assert client.delete(f"/movies/{movie_id}", headers=admin_headers).status_code == 204
    assert client.get(f"/movies/{movie_id}", headers=admin_headers).status_code == 404
    