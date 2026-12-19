"""Testovi za komentare na lokacije."""
import pytest

from app.extensions import db
from app.models import LocationComment, Role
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
def comment(db_client, auth_header, location_id):
    """comment(user, title=..., text=..., loc_id=None) -> odgovor na POST .../comments."""
    def _comment(user, title="Odlično mesto", text="Uhvatio sam tri šarana.", loc_id=None):
        return db_client.post(f"/api/locations/{loc_id or location_id}/comments",
                              json={"title": title, "text": text}, headers=auth_header(user))
    return _comment


def comments_of(client, location_id):
    return client.get(f"/api/locations/{location_id}/comments").get_json()["comments"]


# ------------------------------------------------------------ dodavanje

def test_fisherman_comments(db_client, make_user, comment, location_id):
    user = make_user()

    response = comment(user, title="  Odlično mesto  ")

    assert response.status_code == 201
    data = response.get_json()["comment"]
    assert data["title"] == "Odlično mesto"
    assert data["text"] == "Uhvatio sam tri šarana."
    assert data["location_id"] == location_id
    assert data["image"] is None
    assert data["user"] == {"id": user.id, "first_name": user.first_name,
                            "last_name": user.last_name, "profile_image": None}


def test_location_author_can_comment_own_location(db_client, author, comment):
    # Specifikacija: komentar ostavlja korisnik, "bilo da je autor ili ribolovac".
    assert comment(author).status_code == 201


@pytest.mark.parametrize(
    "title, text",
    [("", "tekst"), ("   ", "tekst"), ("x" * 101, "tekst"), (None, "tekst"),
     ("naslov", ""), ("naslov", "x" * 2001), ("naslov", 5)],
)
def test_invalid_comment(db_client, make_user, comment, title, text):
    response = comment(make_user(), title=title, text=text)

    assert response.status_code == 400
    assert response.get_json()["fields"]
    assert LocationComment.query.count() == 0


@pytest.mark.parametrize("body", [{"title": "a"}, {"text": "b"}, {"title": "a", "text": "b",
                                                                  "user_id": 1}, ["a"]])
def test_invalid_comment_body(db_client, make_user, auth_header, location_id, body):
    response = db_client.post(f"/api/locations/{location_id}/comments", json=body,
                              headers=auth_header(make_user()))

    assert response.status_code == 400


def test_comment_requires_login(db_client, location_id):
    response = db_client.post(f"/api/locations/{location_id}/comments",
                              json={"title": "a", "text": "b"})

    assert response.status_code == 401


def test_comment_on_missing_location(db_client, make_user, comment):
    assert comment(make_user(), loc_id=999).status_code == 404


# ------------------------------------------------------------ pregled

def test_list_is_public_newest_first(db_client, make_user, comment, location_id):
    comment(make_user(), title="Prvi")
    comment(make_user(), title="Drugi")

    response = db_client.get(f"/api/locations/{location_id}/comments")

    assert response.status_code == 200
    assert [c["title"] for c in response.get_json()["comments"]] == ["Drugi", "Prvi"]
    location = db_client.get(f"/api/locations/{location_id}").get_json()["location"]
    assert location["comment_count"] == 2


def test_list_for_missing_location(db_client):
    assert db_client.get("/api/locations/999/comments").status_code == 404


# ------------------------------------------------------------ izmena

def test_owner_updates_comment(db_client, make_user, auth_header, comment):
    user = make_user()
    comment_id = comment(user).get_json()["comment"]["id"]

    response = db_client.patch(f"/api/comments/{comment_id}", json={"text": "Novi tekst"},
                               headers=auth_header(user))

    assert response.status_code == 200
    data = response.get_json()["comment"]
    assert data["text"] == "Novi tekst"
    assert data["title"] == "Odlično mesto"  # nije poslato → ostaje isto


def test_other_user_cannot_update_comment(db_client, make_user, author, auth_header, comment):
    comment_id = comment(make_user()).get_json()["comment"]["id"]

    for other in (make_user(), author, make_user(role=Role.ADMIN)):
        response = db_client.patch(f"/api/comments/{comment_id}", json={"text": "X"},
                                   headers=auth_header(other))
        assert response.status_code == 403


@pytest.mark.parametrize("body", [{}, {"title": ""}, {"text": None}, {"location_id": 2}])
def test_invalid_update(db_client, make_user, auth_header, comment, body):
    user = make_user()
    comment_id = comment(user).get_json()["comment"]["id"]

    response = db_client.patch(f"/api/comments/{comment_id}", json=body,
                               headers=auth_header(user))

    assert response.status_code == 400


def test_update_missing_comment(db_client, make_user, auth_header):
    response = db_client.patch("/api/comments/999", json={"text": "X"},
                               headers=auth_header(make_user()))

    assert response.status_code == 404


# ------------------------------------------------------------ brisanje

def test_owner_deletes_comment(db_client, make_user, auth_header, comment):
    user = make_user()
    comment_id = comment(user).get_json()["comment"]["id"]

    response = db_client.delete(f"/api/comments/{comment_id}", headers=auth_header(user))

    assert response.status_code == 200
    assert LocationComment.query.count() == 0


def test_admin_deletes_any_comment(db_client, make_user, auth_header, comment):
    comment_id = comment(make_user()).get_json()["comment"]["id"]

    response = db_client.delete(f"/api/comments/{comment_id}",
                                headers=auth_header(make_user(role=Role.ADMIN)))

    assert response.status_code == 200
    assert LocationComment.query.count() == 0


def test_others_cannot_delete_comment(db_client, make_user, author, auth_header, comment):
    comment_id = comment(make_user()).get_json()["comment"]["id"]

    for other in (make_user(), author):  # ni autor lokacije
        response = db_client.delete(f"/api/comments/{comment_id}", headers=auth_header(other))
        assert response.status_code == 403
    assert LocationComment.query.count() == 1


def test_delete_requires_login_and_existing_comment(db_client, make_user, auth_header, comment):
    comment_id = comment(make_user()).get_json()["comment"]["id"]

    assert db_client.delete(f"/api/comments/{comment_id}").status_code == 401
    assert db_client.delete("/api/comments/999",
                            headers=auth_header(make_user())).status_code == 404


def test_deleting_location_or_user_deletes_comments(db_client, make_user, author, auth_header,
                                                     comment, location_id):
    fisherman = make_user()
    comment(fisherman)
    admin_service.delete_user(fisherman.id)
    db.session.expire_all()
    assert LocationComment.query.count() == 0

    comment(make_user())
    db_client.delete(f"/api/locations/{location_id}", headers=auth_header(author))
    assert LocationComment.query.count() == 0
