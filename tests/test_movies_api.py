def test_movies_require_login(client):
    response = client.get("/movies")
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "unauthorized"


def test_admin_can_create_a_movie(client, admin_headers, enriched):
    response = client.post(
        "/movies", json={"title": "Inception", "release_year": 2010}, headers=admin_headers
    )
    assert response.status_code == 201
    body = response.json()
    assert body["title"] == "Inception"
    assert body["rating"] is None
    assert body["enrichment_status"] == "PENDING"
    assert enriched == [(body["id"], "Inception", 2010)]
