"""Testovi za /api/auth/me i /api/auth/logout (crna lista tokena u Redis-u)."""
from datetime import timedelta

from flask_jwt_extended import create_access_token, decode_token

from app.extensions import db, get_redis

ME = "/api/auth/me"
LOGOUT = "/api/auth/logout"


def bearer(token):
    return {"Authorization": f"Bearer {token}"}


def login_token(client, user, password="tajna123"):
    response = client.post("/api/auth/login", json={"email": user.email, "password": password})
    assert response.status_code == 200
    return response.get_json()["access_token"]


# ---------------------------------------------------------------------- /me

def test_me_returns_logged_in_user(db_client, make_user):
    user = make_user()
    token = login_token(db_client, user)

    response = db_client.get(ME, headers=bearer(token))

    assert response.status_code == 200
    body = response.get_json()["user"]
    assert body["id"] == user.id
    assert body["email"] == user.email
    assert "password_hash" not in body


def test_me_without_token_returns_401(db_client):
    response = db_client.get(ME)

    assert response.status_code == 401
    assert response.get_json() == {"error": "Niste prijavljeni."}


def test_me_with_garbage_token_returns_401(db_client):
    response = db_client.get(ME, headers=bearer("ovo.nije.token"))

    assert response.status_code == 401
    assert response.get_json()["error"].startswith("Neispravan token")


def test_me_with_token_signed_by_other_key_returns_401(db_client, make_user, db_app):
    user = make_user()
    real_key = db_app.config["JWT_SECRET_KEY"]
    db_app.config["JWT_SECRET_KEY"] = "neki-drugi-tajni-kljuc-od-32-bajta!!"
    try:
        forged = create_access_token(identity=str(user.id))
    finally:
        db_app.config["JWT_SECRET_KEY"] = real_key

    response = db_client.get(ME, headers=bearer(forged))

    assert response.status_code == 401


def test_me_with_expired_token_returns_401(db_client, make_user):
    user = make_user()
    expired = create_access_token(identity=str(user.id), expires_delta=timedelta(seconds=-1))

    response = db_client.get(ME, headers=bearer(expired))

    assert response.status_code == 401
    assert response.get_json()["error"].startswith("Sesija je istekla")


def test_token_of_deleted_user_returns_401(db_client, make_user):
    user = make_user()
    token = login_token(db_client, user)
    db.session.delete(user)
    db.session.commit()

    response = db_client.get(ME, headers=bearer(token))

    assert response.status_code == 401
    assert response.get_json() == {"error": "Nalog više ne postoji."}


# ------------------------------------------------------------------- odjava

def test_logout_revokes_token(db_client, make_user):
    user = make_user()
    token = login_token(db_client, user)

    response = db_client.post(LOGOUT, headers=bearer(token))

    assert response.status_code == 200
    after = db_client.get(ME, headers=bearer(token))
    assert after.status_code == 401
    assert after.get_json()["error"].startswith("Odjavljeni ste")


def test_blacklist_key_expires_with_token(db_client, make_user, db_app):
    user = make_user()
    token = login_token(db_client, user)
    jti = decode_token(token)["jti"]

    db_client.post(LOGOUT, headers=bearer(token))

    ttl = get_redis().ttl(f"jwt_blacklist:{jti}")
    lifetime = db_app.config["JWT_ACCESS_TOKEN_EXPIRES"].total_seconds()
    assert lifetime - 10 < ttl <= lifetime


def test_logout_twice_returns_401(db_client, make_user):
    token = login_token(db_client, make_user())
    db_client.post(LOGOUT, headers=bearer(token))

    assert db_client.post(LOGOUT, headers=bearer(token)).status_code == 401


def test_logout_without_token_returns_401(db_client):
    assert db_client.post(LOGOUT).status_code == 401


def test_logout_affects_only_that_token(db_client, make_user):
    # Isti korisnik prijavljen na dva uređaja: odjava na jednom ne odjavljuje drugi.
    user = make_user()
    phone = login_token(db_client, user)
    laptop = login_token(db_client, user)

    db_client.post(LOGOUT, headers=bearer(phone))

    assert db_client.get(ME, headers=bearer(phone)).status_code == 401
    assert db_client.get(ME, headers=bearer(laptop)).status_code == 200


def test_login_again_after_logout_works(db_client, make_user):
    user = make_user()
    db_client.post(LOGOUT, headers=bearer(login_token(db_client, user)))

    new_token = login_token(db_client, user)

    assert db_client.get(ME, headers=bearer(new_token)).status_code == 200
