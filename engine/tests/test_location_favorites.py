"""Testovi za omiljene lokacije (/api/locations/<id>/favorite i /api/locations/favorites)."""
import pytest

from app.extensions import db
from app.models import LocationFavorite, Role
from app.services import admin_service
from tests.test_locations import valid_payload


@pytest.fixture
def author(make_user):
    return make_user(role=Role.AUTHOR)


@pytest.fixture
def new_location(db_client, author, auth_header):
    """new_location(name) -> id nove lokacije autora."""
    def _new(name="Dunav"):
        response = db_client.post("/api/locations", json=valid_payload(name=name),
                                  headers=auth_header(author))
        return response.get_json()["location"]["id"]
    return _new


@pytest.fixture
def location_id(new_location):
    return new_location()


def url(location_id):
    return f"/api/locations/{location_id}/favorite"


def test_add_to_favorites(db_client, make_user, auth_header, location_id):
    response = db_client.put(url(location_id), headers=auth_header(make_user()))

    assert response.status_code == 200
    assert response.get_json() == {"favorite": True, "favorite_count": 1}
    location = db_client.get(f"/api/locations/{location_id}").get_json()["location"]
    assert location["favorite_count"] == 1


def test_adding_twice_is_not_an_error(db_client, make_user, auth_header, location_id):
    headers = auth_header(make_user())
    db_client.put(url(location_id), headers=headers)

    response = db_client.put(url(location_id), headers=headers)

    assert response.status_code == 200
    assert response.get_json() == {"favorite": True, "favorite_count": 1}
    assert LocationFavorite.query.count() == 1


def test_count_from_several_users(db_client, make_user, auth_header, location_id):
    db_client.put(url(location_id), headers=auth_header(make_user()))
    response = db_client.put(url(location_id), headers=auth_header(make_user(role=Role.AUTHOR)))

    assert response.get_json()["favorite_count"] == 2


def test_author_cannot_favorite_own_location(db_client, author, auth_header, location_id):
    response = db_client.put(url(location_id), headers=auth_header(author))

    assert response.status_code == 403
    assert LocationFavorite.query.count() == 0


def test_remove_from_favorites(db_client, make_user, auth_header, location_id):
    headers = auth_header(make_user())
    db_client.put(url(location_id), headers=headers)

    response = db_client.delete(url(location_id), headers=headers)

    assert response.status_code == 200
    assert response.get_json() == {"favorite": False, "favorite_count": 0}
    assert LocationFavorite.query.count() == 0


def test_removing_when_not_favorite_is_not_an_error(db_client, make_user, auth_header,
                                                    location_id):
    response = db_client.delete(url(location_id), headers=auth_header(make_user()))

    assert response.status_code == 200
    assert response.get_json()["favorite"] is False


def test_is_favorite(db_client, make_user, auth_header, location_id):
    headers = auth_header(make_user())

    assert db_client.get(url(location_id), headers=headers).get_json() == {"favorite": False}
    db_client.put(url(location_id), headers=headers)
    assert db_client.get(url(location_id), headers=headers).get_json() == {"favorite": True}


@pytest.mark.parametrize("method", ["get", "put", "delete"])
def test_favorite_requires_login(db_client, location_id, method):
    assert getattr(db_client, method)(url(location_id)).status_code == 401


@pytest.mark.parametrize("method", ["get", "put", "delete"])
def test_favorite_missing_location(db_client, make_user, auth_header, method):
    response = getattr(db_client, method)(url(999), headers=auth_header(make_user()))

    assert response.status_code == 404


def test_my_favorites_newest_first(db_client, make_user, auth_header, new_location):
    first, second, other = new_location("Prva"), new_location("Druga"), new_location("Treća")
    user, someone_else = make_user(), make_user()
    headers = auth_header(user)
    db_client.put(url(first), headers=headers)
    db_client.put(url(second), headers=headers)
    db_client.put(url(other), headers=auth_header(someone_else))

    response = db_client.get("/api/locations/favorites", headers=headers)

    assert response.status_code == 200
    assert [loc["name"] for loc in response.get_json()["locations"]] == ["Druga", "Prva"]


def test_my_favorites_empty_and_requires_login(db_client, make_user, auth_header):
    response = db_client.get("/api/locations/favorites", headers=auth_header(make_user()))

    assert response.get_json() == {"locations": []}
    assert db_client.get("/api/locations/favorites").status_code == 401


def test_deleting_location_or_user_deletes_favorites(db_client, make_user, author, auth_header,
                                                      location_id):
    fisherman = make_user()
    db_client.put(url(location_id), headers=auth_header(fisherman))
    admin_service.delete_user(fisherman.id)
    db.session.expire_all()
    assert LocationFavorite.query.count() == 0

    db_client.put(url(location_id), headers=auth_header(make_user()))
    db_client.delete(f"/api/locations/{location_id}", headers=auth_header(author))
    assert LocationFavorite.query.count() == 0
