import pytest


def add(client, headers, title="Inception", **extra):
    return client.post("/movies", json={"title": title, **extra}, headers=headers)


def test_create_returns_a_pending_movie_without_rating(client, admin_headers):
    response = add(client, admin_headers, director="Nolan", release_year=2010)
    assert response.status_code == 201
    body = response.json()
    assert body["title"] == "Inception"
    assert body["rating"] is None
    assert body["enrichment_status"] == "PENDING"


@pytest.mark.parametrize(
    "payload",
    [
        {},                                    # title missing
        {"title": ""},                         # empty title
        {"title": "   "},                      # blank after stripping
        {"title": "X", "release_year": 1700},  # before cinema existed
        {"title": "X", "release_year": 3000},  # far future
        {"title": "X", "rating": 9.0},         # rating cannot be set on create
    ],
)
def test_invalid_create_is_rejected(client, admin_headers, payload):
    response = client.post("/movies", json=payload, headers=admin_headers)
    assert response.status_code == 422
    body = response.json()
    assert "error" in body
    assert "detail" not in body  # our format, not FastAPI's default


def test_missing_movie_is_404(client, admin_headers):
    response = client.get("/movies/999", headers=admin_headers)
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


def test_update_with_empty_body_is_rejected(client, admin_headers):
    movie_id = add(client, admin_headers).json()["id"]
    response = client.patch(f"/movies/{movie_id}", json={}, headers=admin_headers)
    assert response.status_code == 422


def test_update_rejects_rating_out_of_range(client, admin_headers):
    movie_id = add(client, admin_headers).json()["id"]
    response = client.patch(f"/movies/{movie_id}", json={"rating": 11}, headers=admin_headers)
    assert response.status_code == 422


def test_list_can_be_filtered_by_title(client, admin_headers):
    add(client, admin_headers, "Inception")
    add(client, admin_headers, "Interstellar")
    add(client, admin_headers, "The Matrix")

    response = client.get("/movies", params={"title": "Inter"}, headers=admin_headers)
    assert response.status_code == 200
    assert [m["title"] for m in response.json()] == ["Interstellar"]


def test_list_can_be_sorted_by_rating(client, admin_headers):
    low = add(client, admin_headers, "Low").json()["id"]
    high = add(client, admin_headers, "High").json()["id"]
    client.patch(f"/movies/{low}", json={"rating": 5.0}, headers=admin_headers)
    client.patch(f"/movies/{high}", json={"rating": 9.0}, headers=admin_headers)

    desc = client.get("/movies", params={"sort_by": "rating", "order": "desc"}, headers=admin_headers)
    asc = client.get("/movies", params={"sort_by": "rating", "order": "asc"}, headers=admin_headers)
    assert [m["title"] for m in desc.json()] == ["High", "Low"]
    assert [m["title"] for m in asc.json()] == ["Low", "High"]


def test_unknown_sort_column_is_rejected(client, admin_headers):
    response = client.get("/movies", params={"sort_by": "password"}, headers=admin_headers)
    assert response.status_code == 422

def test_no_movies(client, admin_headers):
    response = client.get("/movies", params={"limit": 0}, headers=admin_headers)
    assert response.status_code == 422
