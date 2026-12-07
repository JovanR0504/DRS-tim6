"""Testovi prijave (POST /api/auth/login) i Redis blokade – koriste test bazu i Redis."""
from flask_jwt_extended import decode_token

from app.extensions import get_redis
from tests.test_register import valid_data

URL = "/api/auth/login"
EMAIL = "petar@example.com"
PASSWORD = "tajna123"


def register(client):
    response = client.post("/api/auth/register", json=valid_data(email=EMAIL, password=PASSWORD))
    assert response.status_code == 201
    return response.get_json()["user"]


def login(client, email=EMAIL, password=PASSWORD):
    return client.post(URL, json={"email": email, "password": password})


def test_login_returns_token_and_user(db_client):
    user = register(db_client)

    response = login(db_client)

    assert response.status_code == 200
    body = response.get_json()
    assert body["user"] == user
    claims = decode_token(body["access_token"])
    assert claims["sub"] == str(user["id"])
    assert claims["role"] == "fisherman"


def test_login_email_is_case_insensitive(db_client):
    register(db_client)

    assert login(db_client, email="  PETAR@Example.com ").status_code == 200


def test_wrong_password_returns_401(db_client):
    register(db_client)

    response = login(db_client, password="pogresna1")

    assert response.status_code == 401
    assert response.get_json()["error"] == "Pogrešan email ili lozinka."


def test_unknown_email_returns_same_401(db_client):
    response = login(db_client, email="nepostojeci@example.com")

    assert response.status_code == 401
    assert response.get_json()["error"] == "Pogrešan email ili lozinka."


def test_third_failure_blocks_for_15_minutes(db_client):
    register(db_client)

    assert login(db_client, password="pogresna1").status_code == 401
    assert login(db_client, password="pogresna2").status_code == 401
    third = login(db_client, password="pogresna3")

    assert third.status_code == 429
    assert "15 min" in third.get_json()["error"]
    ttl = get_redis().ttl(f"login_block:{EMAIL}")
    assert 14 * 60 < ttl <= 15 * 60


def test_correct_password_is_rejected_while_blocked(db_client):
    register(db_client)
    for _ in range(3):
        login(db_client, password="pogresna1")

    assert login(db_client).status_code == 429


def test_login_works_again_after_block_expires(db_client):
    register(db_client)
    for _ in range(3):
        login(db_client, password="pogresna1")

    get_redis().delete(f"login_block:{EMAIL}")  # kao da je prošlo 15 minuta

    assert login(db_client).status_code == 200


def test_successful_login_resets_failure_counter(db_client):
    register(db_client)
    login(db_client, password="pogresna1")
    login(db_client, password="pogresna2")

    assert login(db_client).status_code == 200
    assert get_redis().get(f"login_fail:{EMAIL}") is None
    # Posle uspešne prijave brojanje kreće od nule: još dva promašaja ne blokiraju.
    assert login(db_client, password="pogresna1").status_code == 401
    assert login(db_client, password="pogresna2").status_code == 401


def test_failure_counter_has_ttl(db_client):
    login(db_client, email="neko@example.com", password="pogresna1")

    assert get_redis().ttl("login_fail:neko@example.com") > 0


def test_unknown_email_is_also_blocked_after_three_attempts(db_client):
    for _ in range(2):
        login(db_client, email="nepostojeci@example.com")

    assert login(db_client, email="nepostojeci@example.com").status_code == 429


def test_login_missing_fields_returns_400(db_client):
    response = db_client.post(URL, json={"email": EMAIL})

    assert response.status_code == 400
    assert response.get_json()["fields"]["password"] == "Obavezno polje."


def test_login_empty_values_return_400_and_do_not_count(db_client):
    response = db_client.post(URL, json={"email": "", "password": ""})

    assert response.status_code == 400
    assert get_redis().get("login_fail:") is None


def test_login_without_json_returns_400(db_client):
    response = db_client.post(URL, data="email=x", content_type="application/x-www-form-urlencoded")

    assert response.status_code == 400
