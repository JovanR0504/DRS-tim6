"""Testovi registracije (POST /api/auth/register) – koriste test bazu."""
from datetime import date, timedelta

import pytest

from app.models import Role, User

URL = "/api/auth/register"


def valid_data(**changes):
    data = {
        "first_name": "Petar",
        "last_name": "Petrović",
        "email": "petar@example.com",
        "password": "tajna123",
        "date_of_birth": "1999-05-21",
        "gender": "male",
        "country": "Srbija",
        "street": "Bulevar oslobođenja",
        "street_number": "12a",
    }
    data.update(changes)
    return data


def test_register_creates_fisherman(db_client, db_app):
    response = db_client.post(URL, json=valid_data())

    assert response.status_code == 201
    user = response.get_json()["user"]
    assert user["email"] == "petar@example.com"
    assert user["role"] == "fisherman"
    assert user["date_of_birth"] == "1999-05-21"
    assert user["profile_image"] is None
    assert "password" not in user and "password_hash" not in user

    saved = User.query.filter_by(email="petar@example.com").one()
    assert saved.role == Role.FISHERMAN
    assert saved.check_password("tajna123")


def test_register_normalizes_email_and_trims_text(db_client):
    response = db_client.post(
        URL, json=valid_data(email="  Petar@Example.COM ", first_name="  Petar  ")
    )

    assert response.status_code == 201
    user = response.get_json()["user"]
    assert user["email"] == "petar@example.com"
    assert user["first_name"] == "Petar"


def test_register_duplicate_email_returns_409(db_client):
    db_client.post(URL, json=valid_data())

    response = db_client.post(URL, json=valid_data(email="PETAR@example.com"))

    assert response.status_code == 409
    assert response.get_json()["fields"]["email"] == "Email je zauzet."


def test_register_cannot_choose_role(db_client):
    response = db_client.post(URL, json=valid_data(role="admin"))

    assert response.status_code == 400
    assert response.get_json()["fields"]["role"] == "Nepoznato polje."
    assert User.query.count() == 0


@pytest.mark.parametrize(
    "field", ["first_name", "last_name", "email", "password", "date_of_birth",
              "gender", "country", "street", "street_number"],
)
def test_register_missing_field_returns_400(db_client, field):
    data = valid_data()
    del data[field]

    response = db_client.post(URL, json=data)

    assert response.status_code == 400
    body = response.get_json()
    assert body["error"] == "Neispravni podaci."
    assert body["fields"][field] == "Obavezno polje."


@pytest.mark.parametrize(
    "changes, field",
    [
        ({"first_name": "   "}, "first_name"),
        ({"first_name": "x" * 51}, "first_name"),
        ({"email": "nije-email"}, "email"),
        ({"password": "kratka1"}, "password"),
        ({"password": "samoslova"}, "password"),
        ({"password": "12345678"}, "password"),
        ({"date_of_birth": "21.05.1999"}, "date_of_birth"),
        ({"date_of_birth": (date.today() + timedelta(days=1)).isoformat()}, "date_of_birth"),
        ({"gender": "muski"}, "gender"),
        ({"street_number": "12345678901"}, "street_number"),
        ({"country": 123}, "country"),
    ],
)
def test_register_invalid_value_returns_400(db_client, changes, field):
    response = db_client.post(URL, json=valid_data(**changes))

    assert response.status_code == 400
    assert field in response.get_json()["fields"]
    assert User.query.count() == 0


def test_register_without_json_body_returns_400(db_client):
    response = db_client.post(URL, data="nije json", content_type="text/plain")

    assert response.status_code == 400
    assert response.get_json()["error"] == "Telo zahteva mora biti JSON objekat."


def test_register_with_json_list_returns_400(db_client):
    response = db_client.post(URL, json=[valid_data()])

    assert response.status_code == 400


def test_register_keeps_serbian_letters(db_client):
    response = db_client.post(
        URL, json=valid_data(first_name="Đorđe", last_name="Šćekić", street="Čika Ljubina")
    )

    assert response.status_code == 201
    saved = User.query.filter_by(email="petar@example.com").one()
    assert (saved.first_name, saved.last_name, saved.street) == ("Đorđe", "Šćekić", "Čika Ljubina")
