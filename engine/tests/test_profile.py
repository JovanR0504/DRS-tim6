"""Testovi za izmenu profila i lozinke (/api/users/me...)."""
import pytest

from app.extensions import db
from app.models import Role, User

PROFILE = "/api/users/me"
PASSWORD = "/api/users/me/password"


def reload(user):
    db.session.expire_all()
    return db.session.get(User, user.id)


def login(client, email, password):
    return client.post("/api/auth/login", json={"email": email, "password": password})


# ------------------------------------------------------------------- profil

def test_update_all_fields_except_email(db_client, make_user, auth_header):
    user = make_user()
    changes = {
        "first_name": "  Petar ",
        "last_name": "Petrović",
        "date_of_birth": "1999-05-21",
        "gender": "male",
        "country": "Crna Gora",
        "street": "Njegoševa",
        "street_number": "7b",
    }

    response = db_client.patch(PROFILE, json=changes, headers=auth_header(user))

    assert response.status_code == 200
    body = response.get_json()["user"]
    assert body == {**body, **changes, "first_name": "Petar"}
    assert reload(user).street == "Njegoševa"


def test_update_one_field_keeps_others(db_client, make_user, auth_header):
    user = make_user()

    db_client.patch(PROFILE, json={"country": "Hrvatska"}, headers=auth_header(user))

    saved = reload(user)
    assert saved.country == "Hrvatska"
    assert saved.first_name == "Test"


def test_update_affects_only_logged_in_user(db_client, make_user, auth_header):
    user, other = make_user(), make_user()

    db_client.patch(PROFILE, json={"first_name": "Novo"}, headers=auth_header(user))

    assert reload(other).first_name == "Test"


@pytest.mark.parametrize(
    "changes, field",
    [
        ({"first_name": "   "}, "first_name"),
        ({"last_name": "x" * 51}, "last_name"),
        ({"email": "nije-email"}, "email"),
        ({"date_of_birth": "2999-01-01"}, "date_of_birth"),
        ({"gender": "drugo"}, "gender"),
        ({"country": None}, "country"),
        ({"role": "admin"}, "role"),
        ({"password": "novaLozinka1"}, "password"),
        ({"profile_image": "/neka/putanja.jpg"}, "profile_image"),
    ],
)
def test_invalid_profile_data_returns_400(db_client, make_user, auth_header, changes, field):
    user = make_user()

    response = db_client.patch(PROFILE, json=changes, headers=auth_header(user))

    assert response.status_code == 400
    assert field in response.get_json()["fields"]
    assert reload(user).role == Role.FISHERMAN


@pytest.mark.parametrize("body", [{}, {"current_password": "tajna123"}])
def test_update_without_changes_returns_400(db_client, make_user, auth_header, body):
    response = db_client.patch(PROFILE, json=body, headers=auth_header(make_user()))

    assert response.status_code == 400


def test_update_with_non_json_body_returns_400(db_client, make_user, auth_header):
    response = db_client.patch(PROFILE, data="x", headers=auth_header(make_user()))

    assert response.status_code == 400


def test_update_without_token_returns_401(db_client):
    assert db_client.patch(PROFILE, json={"first_name": "A"}).status_code == 401


# -------------------------------------------------------------------- email

def test_change_email_with_password(db_client, make_user, auth_header):
    user = make_user()
    body = {"email": " Novi@Example.com ", "current_password": "tajna123"}

    response = db_client.patch(PROFILE, json=body, headers=auth_header(user))

    assert response.status_code == 200
    assert response.get_json()["user"]["email"] == "novi@example.com"
    assert login(db_client, "novi@example.com", "tajna123").status_code == 200


@pytest.mark.parametrize("extra", [{}, {"current_password": "pogresna1"}])
def test_change_email_needs_correct_password(db_client, make_user, auth_header, extra):
    user = make_user(email="staro@example.com")

    response = db_client.patch(
        PROFILE, json={"email": "novo@example.com", **extra}, headers=auth_header(user)
    )

    assert response.status_code == 400
    assert "current_password" in response.get_json()["fields"]
    assert reload(user).email == "staro@example.com"


def test_same_email_does_not_need_password(db_client, make_user, auth_header):
    user = make_user(email="isti@example.com")

    response = db_client.patch(
        PROFILE, json={"email": "ISTI@example.com"}, headers=auth_header(user)
    )

    assert response.status_code == 200


def test_taken_email_returns_409(db_client, make_user, auth_header):
    make_user(email="zauzet@example.com")
    user = make_user()
    body = {"email": "Zauzet@example.com", "current_password": "tajna123"}

    response = db_client.patch(PROFILE, json=body, headers=auth_header(user))

    assert response.status_code == 409


# ------------------------------------------------------------------ lozinka

def test_change_password(db_client, make_user, auth_header):
    user = make_user()
    body = {"current_password": "tajna123", "new_password": "novaLozinka1"}

    response = db_client.put(PASSWORD, json=body, headers=auth_header(user))

    assert response.status_code == 200
    assert login(db_client, user.email, "tajna123").status_code == 401
    assert login(db_client, user.email, "novaLozinka1").status_code == 200


def test_password_spaces_are_kept(db_client, make_user, auth_header):
    user = make_user(password=" razmak123 ")
    body = {"current_password": " razmak123 ", "new_password": " novaLozinka1 "}

    response = db_client.put(PASSWORD, json=body, headers=auth_header(user))

    assert response.status_code == 200
    assert reload(user).check_password(" novaLozinka1 ")


def test_wrong_current_password_returns_400(db_client, make_user, auth_header):
    user = make_user()
    body = {"current_password": "pogresna1", "new_password": "novaLozinka1"}

    response = db_client.put(PASSWORD, json=body, headers=auth_header(user))

    assert response.status_code == 400
    assert reload(user).check_password("tajna123")


@pytest.mark.parametrize(
    "body, field",
    [
        ({"new_password": "novaLozinka1"}, "current_password"),
        ({"current_password": "tajna123"}, "new_password"),
        ({"current_password": "tajna123", "new_password": "kratka1"}, "new_password"),
        ({"current_password": "tajna123", "new_password": "bezCifara"}, "new_password"),
    ],
)
def test_invalid_password_data_returns_400(db_client, make_user, auth_header, body, field):
    user = make_user()

    response = db_client.put(PASSWORD, json=body, headers=auth_header(user))

    assert response.status_code == 400
    assert field in response.get_json()["fields"]


def test_change_password_without_token_returns_401(db_client):
    assert db_client.put(PASSWORD, json={}).status_code == 401
