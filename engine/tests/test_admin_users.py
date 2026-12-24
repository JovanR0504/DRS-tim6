"""Testovi za admin listu i brisanje korisnika (/api/admin/users)."""
import io

import pytest

from app.extensions import db
from app.models import AuthorRequest, Role, User
from tests.test_locations import valid_payload

USERS = "/api/admin/users"


@pytest.fixture
def admin(make_user):
    return make_user(role=Role.ADMIN)


@pytest.fixture
def admin_header(admin, auth_header):
    return auth_header(admin)


def exists(user_id):
    db.session.expire_all()
    return db.session.get(User, user_id) is not None


# -------------------------------------------------------------------- lista

def test_admin_lists_all_users(db_client, make_user, admin, admin_header):
    fisherman, author = make_user(), make_user(role=Role.AUTHOR)

    response = db_client.get(USERS, headers=admin_header)

    assert response.status_code == 200
    users = response.get_json()["users"]
    assert [u["id"] for u in users] == [admin.id, fisherman.id, author.id]
    assert all("password_hash" not in u for u in users)


def test_filter_by_role(db_client, make_user, admin_header):
    make_user()
    author = make_user(role=Role.AUTHOR)

    response = db_client.get(f"{USERS}?role=author", headers=admin_header)

    assert [u["id"] for u in response.get_json()["users"]] == [author.id]


@pytest.mark.parametrize("role", ["x", ""])
def test_invalid_role_filter_returns_400(db_client, admin_header, role):
    assert db_client.get(f"{USERS}?role={role}", headers=admin_header).status_code == 400


# ----------------------------------------------------------------- brisanje

@pytest.mark.parametrize("role", [Role.FISHERMAN, Role.AUTHOR])
def test_admin_deletes_user(db_client, make_user, admin_header, role):
    user_id = make_user(role=role).id

    response = db_client.delete(f"{USERS}/{user_id}", headers=admin_header)

    assert response.status_code == 200
    assert not exists(user_id)


def test_delete_removes_requests_and_token_stops_working(
    db_client, make_user, auth_header, admin_header
):
    user = make_user()
    user_id, headers = user.id, auth_header(user)
    assert db_client.post("/api/author-requests", headers=headers).status_code == 201

    db_client.delete(f"{USERS}/{user_id}", headers=admin_header)

    assert AuthorRequest.query.count() == 0
    assert db_client.get("/api/auth/me", headers=headers).status_code == 401


def test_delete_removes_profile_image(
    db_client, db_app, make_user, auth_header, admin_header, tmp_path, monkeypatch
):
    monkeypatch.setitem(db_app.config, "UPLOAD_FOLDER", str(tmp_path))
    user = make_user()
    user_id, headers = user.id, auth_header(user)
    upload = db_client.put(
        "/api/users/me/image",
        data={"image": (io.BytesIO(b"\x89PNG\r\n\x1a\nslika"), "a.png")},
        content_type="multipart/form-data",
        headers=headers,
    )
    assert upload.status_code == 200

    db_client.delete(f"{USERS}/{user_id}", headers=admin_header)

    assert list(tmp_path.glob("profiles/*")) == []


def test_delete_author_removes_location_images(
    db_client, db_app, make_user, auth_header, admin_header, tmp_path, monkeypatch
):
    monkeypatch.setitem(db_app.config, "UPLOAD_FOLDER", str(tmp_path))
    author = make_user(role=Role.AUTHOR)
    other = make_user(role=Role.AUTHOR)
    png = b"\x89PNG\r\n\x1a\nslika"

    def create_location_with_image(user):
        headers = auth_header(user)
        created = db_client.post("/api/locations", json=valid_payload(), headers=headers)
        location_id = created.get_json()["location"]["id"]
        upload = db_client.put(
            f"/api/locations/{location_id}/image",
            data={"image": (io.BytesIO(png), "a.png")},
            content_type="multipart/form-data",
            headers=headers,
        )
        assert upload.status_code == 200
        return location_id

    create_location_with_image(author)
    create_location_with_image(author)
    kept_id = create_location_with_image(other)
    assert len(list(tmp_path.glob("locations/*"))) == 3

    db_client.delete(f"{USERS}/{author.id}", headers=admin_header)

    # Obrisane su slike obrisanog autora, a tuđa slika je ostala.
    kept = db_client.get(f"/api/locations/{kept_id}").get_json()["location"]["image"]
    assert [p.name for p in tmp_path.glob("locations/*")] == [kept.rsplit("/", 1)[1]]


def test_admin_cannot_delete_self(db_client, admin, admin_header):
    response = db_client.delete(f"{USERS}/{admin.id}", headers=admin_header)

    assert response.status_code == 403
    assert exists(admin.id)


def test_admin_cannot_delete_other_admin(db_client, make_user, admin_header):
    other_id = make_user(role=Role.ADMIN).id

    response = db_client.delete(f"{USERS}/{other_id}", headers=admin_header)

    assert response.status_code == 403
    assert exists(other_id)


def test_delete_unknown_user_returns_404(db_client, admin_header):
    assert db_client.delete(f"{USERS}/999", headers=admin_header).status_code == 404


# ------------------------------------------------------------------ zabrane

@pytest.mark.parametrize("role", [Role.FISHERMAN, Role.AUTHOR])
def test_non_admin_is_forbidden(db_client, make_user, auth_header, role):
    headers = auth_header(make_user(role=role))
    victim_id = make_user().id

    assert db_client.get(USERS, headers=headers).status_code == 403
    assert db_client.delete(f"{USERS}/{victim_id}", headers=headers).status_code == 403
    assert exists(victim_id)


def test_without_token_returns_401(db_client):
    assert db_client.get(USERS).status_code == 401
    assert db_client.delete(f"{USERS}/1").status_code == 401
