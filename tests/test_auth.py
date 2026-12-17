import re

import pytest
from werkzeug.security import generate_password_hash


@pytest.fixture
def auth_client(make_app):
    app = make_app(
        "database",
        overrides={
            "STAFF_USERNAME": "staff",
            "STAFF_PASSWORD_HASH": generate_password_hash(
                "test-only-password"
            ),
            "WTF_CSRF_ENABLED": True,
        },
        seed=False,
    )

    return app.test_client()


def get_csrf_token(client, path="/login"):
    response = client.get(path)

    assert response.status_code == 200

    html = response.get_data(as_text=True)

    match = re.search(
        r'name="csrf_token"\s+value="([^"]+)"',
        html,
    )

    assert match is not None

    return match.group(1)


def login(client, password="test-only-password"):
    token = get_csrf_token(client)

    return client.post(
        "/login",
        data={
            "username": "staff",
            "password": password,
            "csrf_token": token,
        },
    )


def test_public_homepage(auth_client):
    response = auth_client.get("/")

    assert response.status_code == 200


def test_public_login_page(auth_client):
    response = auth_client.get("/login")

    assert response.status_code == 200


@pytest.mark.parametrize(
    "path",
    [
        "/add-person",
        "/manage-address",
    ],
)
def test_protected_pages_require_login(auth_client, path):
    response = auth_client.get(path)

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login")


def test_person_api_requires_login(auth_client):
    response = auth_client.get("/api/persons")

    assert response.status_code == 401


def test_register_person_requires_login(auth_client):
    token = get_csrf_token(auth_client)

    response = auth_client.post(
        "/api/persons",
        json={},
        headers={"X-CSRFToken": token},
    )

    assert response.status_code == 401


def test_update_address_requires_login(auth_client):
    token = get_csrf_token(auth_client)

    response = auth_client.put(
        "/api/persons/010100-002/address",
        json={},
        headers={"X-CSRFToken": token},
    )

    assert response.status_code == 401


def test_invalid_password(auth_client):
    response = login(auth_client, "wrong-password")

    assert response.status_code == 200

    assert (
        b"Invalid username or password."
        in response.data
    )

    with auth_client.session_transaction() as session:
        assert not session.get("logged_in")


def test_valid_login(auth_client):
    response = login(auth_client)

    assert response.status_code == 302

    with auth_client.session_transaction() as session:
        assert session.get("logged_in") is True
        assert session.get("username") == "staff"


def test_staff_can_access_protected_pages(auth_client):
    login(auth_client)

    assert auth_client.get("/add-person").status_code == 200
    assert auth_client.get("/manage-address").status_code == 200


def test_login_requires_csrf(auth_client):
    response = auth_client.post(
        "/login",
        data={
            "username": "staff",
            "password": "test-only-password",
        },
    )

    assert response.status_code == 400

    with auth_client.session_transaction() as session:
        assert not session.get("logged_in")


def test_register_person_requires_csrf(auth_client):
    login(auth_client)

    response = auth_client.post(
        "/api/persons",
        json={},
    )

    assert response.status_code == 400


def test_invalid_csrf_token(auth_client):
    login(auth_client)

    response = auth_client.post(
        "/api/persons",
        json={},
        headers={"X-CSRFToken": "invalid-token"},
    )

    assert response.status_code == 400


def test_logout_requires_post(auth_client):
    login(auth_client)

    response = auth_client.get("/logout")

    assert response.status_code == 405


def test_logout(auth_client):
    login(auth_client)

    token = get_csrf_token(auth_client, "/")

    response = auth_client.post(
        "/logout",
        data={"csrf_token": token},
    )

    assert response.status_code == 302

    with auth_client.session_transaction() as session:
        assert not session.get("logged_in")

    response = auth_client.get("/add-person")

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login")

    response = auth_client.get("/api/persons")

    assert response.status_code == 401


@pytest.mark.parametrize(
    "method, path",
    [
        ("POST", "/api/persons"),
        ("POST", "/api/persons/010100-002/address"),
        ("PUT", "/api/persons/010100-002/address"),
    ],
)
def test_unauthorized_api_without_csrf(auth_client, method, path):
    response = auth_client.open(
        path,
        method=method,
        json={},
    )

    assert response.status_code == 401
    assert response.get_json() == {"401": "Login required"}


@pytest.mark.parametrize(
    "path",
    [
        "/statistics/akstovan",
        "/statistics/taks",
        "/api/statistics/status",
        "/api/statistics/vehicles",
        "/api/statistics/tax",
    ],
)
def test_public_statistics(auth_client, path):
    response = auth_client.get(path)

    assert response.status_code == 200


def test_logout_requires_csrf(auth_client):
    login(auth_client)

    response = auth_client.post("/logout")

    assert response.status_code == 400

    with auth_client.session_transaction() as session:
        assert session.get("logged_in") is True