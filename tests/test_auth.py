import jwt

from app.config import get_settings
from app.enums import Role
from tests.conftest import PASSWORD


def register(client, username="bob", password=PASSWORD, **extra):
    return client.post(
        "/auth/register", json={"username": username, "password": password, **extra}
    )


def login(client, username="bob", password=PASSWORD):
    return client.post("/auth/login", data={"username": username, "password": password})


def test_register_creates_a_user_account(client):
    response = register(client)
    assert response.status_code == 201
    assert response.json() == {"id": 1, "username": "bob", "role": "USER"}


def test_cannot_register_as_admin(client):
    assert register(client, role="ADMIN").status_code == 422


def test_duplicate_username_is_a_conflict(client):
    register(client)
    response = register(client)
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "conflict"


def test_login_returns_a_working_token(client):
    register(client)
    response = login(client)
    assert response.status_code == 200
    token = response.json()["access_token"]

    me = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["username"] == "bob"


def test_wrong_password_and_unknown_user_look_identical(client):
    register(client)
    wrong_password = login(client, password="not-the-password")
    unknown_user = login(client, username="nobody")
    assert wrong_password.status_code == unknown_user.status_code == 401
    assert wrong_password.json() == unknown_user.json()


def test_tampered_token_is_rejected(client, make_user):
    token = make_user("carol", Role.USER)["Authorization"]
    broken = token[:-1] + ("a" if token[-1] != "a" else "b")
    assert client.get("/auth/me", headers={"Authorization": broken}).status_code == 401


def test_role_inside_the_token_is_not_trusted(client, user_repo):
    """A USER holding a validly signed token that *claims* ADMIN is still just a USER."""
    row = user_repo.create("mallory", "unused-hash", "USER")
    s = get_settings()
    token = jwt.encode(
        {"sub": str(row["id"]), "role": "ADMIN", "exp": 4102444800},
        s.jwt_secret,
        algorithm=s.jwt_algorithm,
    )
    response = client.post(
        "/movies", json={"title": "X"}, headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 403
