"""Testovi za ocene lokacija (/api/locations/<id>/rating)."""
import pytest

from app.extensions import db
from app.models import LocationRating, Role
from app.services import admin_service
from tests.test_locations import valid_payload


@pytest.fixture
def author(make_user):
    return make_user(role=Role.AUTHOR)


@pytest.fixture
def location_id(db_client, author, auth_header):
    response = db_client.post("/api/locations", json=valid_payload(), headers=auth_header(author))
    return response.get_json()["location"]["id"]


@pytest.fixture
def rate(db_client, auth_header, location_id):
    """rate(user, value, loc_id=None) -> odgovor na PUT .../rating."""
    def _rate(user, value, loc_id=None):
        return db_client.put(f"/api/locations/{loc_id or location_id}/rating",
                             json={"value": value}, headers=auth_header(user))
    return _rate


def location(db_client, location_id):
    return db_client.get(f"/api/locations/{location_id}").get_json()["location"]


def test_new_location_has_no_ratings(db_client, location_id):
    loc = location(db_client, location_id)

    assert loc["average_rating"] is None
    assert loc["rating_count"] == 0


def test_fisherman_rates_location(db_client, make_user, rate, location_id):
    response = rate(make_user(), 4)

    assert response.status_code == 200
    assert response.get_json() == {"rating": 4, "average_rating": 4.0, "rating_count": 1}
    loc = location(db_client, location_id)
    assert loc["average_rating"] == 4.0 and loc["rating_count"] == 1


def test_average_of_several_ratings(db_client, make_user, rate, location_id):
    rate(make_user(), 5)
    rate(make_user(), 4)
    response = rate(make_user(role=Role.AUTHOR), 4)  # drugi autor sme da oceni tuđu lokaciju

    assert response.get_json()["average_rating"] == 4.33
    assert response.get_json()["rating_count"] == 3


def test_rating_again_changes_existing_rating(db_client, make_user, rate, location_id):
    user = make_user()
    rate(user, 2)

    response = rate(user, 5)

    assert response.get_json() == {"rating": 5, "average_rating": 5.0, "rating_count": 1}
    assert LocationRating.query.count() == 1


def test_author_cannot_rate_own_location(db_client, author, rate):
    response = rate(author, 5)

    assert response.status_code == 403
    assert response.get_json() == {"error": "Ne možete oceniti sopstvenu lokaciju."}
    assert LocationRating.query.count() == 0


@pytest.mark.parametrize("value", [0, 6, -1, 4.5, "4", None, True])
def test_invalid_rating_value(db_client, make_user, rate, value):
    response = rate(make_user(), value)

    assert response.status_code == 400
    assert "value" in response.get_json()["fields"]
    assert LocationRating.query.count() == 0


@pytest.mark.parametrize("body", [{}, {"value": 3, "extra": 1}, ["value", 3]])
def test_invalid_rating_body(db_client, make_user, auth_header, location_id, body):
    response = db_client.put(f"/api/locations/{location_id}/rating", json=body,
                             headers=auth_header(make_user()))

    assert response.status_code == 400


def test_rating_requires_login(db_client, location_id):
    response = db_client.put(f"/api/locations/{location_id}/rating", json={"value": 3})

    assert response.status_code == 401


def test_rate_missing_location(db_client, make_user, rate):
    assert rate(make_user(), 3, loc_id=999).status_code == 404


def test_get_my_rating(db_client, make_user, auth_header, rate, location_id):
    user = make_user()
    url = f"/api/locations/{location_id}/rating"

    assert db_client.get(url, headers=auth_header(user)).get_json() == {"rating": None}
    rate(user, 3)
    assert db_client.get(url, headers=auth_header(user)).get_json() == {"rating": 3}
    assert db_client.get(url).status_code == 401
    assert db_client.get("/api/locations/999/rating", headers=auth_header(user)).status_code == 404


def test_remove_rating(db_client, make_user, auth_header, rate, location_id):
    first, second = make_user(), make_user()
    rate(first, 5)
    rate(second, 3)

    response = db_client.delete(f"/api/locations/{location_id}/rating", headers=auth_header(first))

    assert response.status_code == 200
    assert response.get_json() == {"rating": None, "average_rating": 3.0, "rating_count": 1}


def test_remove_rating_that_does_not_exist(db_client, make_user, auth_header, location_id):
    response = db_client.delete(f"/api/locations/{location_id}/rating",
                                headers=auth_header(make_user()))

    assert response.status_code == 404
    assert response.get_json() == {"error": "Niste ocenili ovu lokaciju."}


def test_list_shows_average_per_location(db_client, make_user, author, auth_header, rate,
                                         location_id):
    other_id = db_client.post("/api/locations", json=valid_payload(name="Druga"),
                              headers=auth_header(author)).get_json()["location"]["id"]
    rate(make_user(), 2)
    rate(make_user(), 5, loc_id=other_id)

    locations = db_client.get("/api/locations").get_json()["locations"]

    averages = {loc["id"]: (loc["average_rating"], loc["rating_count"]) for loc in locations}
    assert averages == {location_id: (2.0, 1), other_id: (5.0, 1)}


def test_deleting_location_or_user_deletes_ratings(db_client, make_user, author, auth_header,
                                                    rate, location_id):
    fisherman = make_user()
    rate(fisherman, 4)
    admin_service.delete_user(fisherman.id)
    db.session.expire_all()
    assert LocationRating.query.count() == 0
    assert location(db_client, location_id)["rating_count"] == 0

    rate(make_user(), 5)
    db_client.delete(f"/api/locations/{location_id}", headers=auth_header(author))
    assert LocationRating.query.count() == 0
