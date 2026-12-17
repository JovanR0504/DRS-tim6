"""Testovi za sliku lokacije (PUT/DELETE /api/locations/<id>/image)."""
import io

import pytest

from app.extensions import db
from app.models import Location, Role
from app.services.image_service import MAX_IMAGE_BYTES
from tests.test_locations import valid_payload

PNG = b"\x89PNG\r\n\x1a\n" + b"png-sadrzaj"
JPG = b"\xff\xd8\xff" + b"jpg-sadrzaj"


@pytest.fixture(autouse=True)
def upload_folder(db_app, tmp_path, monkeypatch):
    """Testovi pišu u privremeni folder, a ne u engine/uploads."""
    monkeypatch.setitem(db_app.config, "UPLOAD_FOLDER", str(tmp_path))
    return tmp_path


@pytest.fixture
def author(make_user):
    return make_user(role=Role.AUTHOR)


@pytest.fixture
def location_id(db_client, author, auth_header):
    response = db_client.post("/api/locations", json=valid_payload(), headers=auth_header(author))
    return response.get_json()["location"]["id"]


def upload(client, location_id, headers, content=PNG, filename="slika.png"):
    return client.put(
        f"/api/locations/{location_id}/image",
        data={"image": (io.BytesIO(content), filename)},
        content_type="multipart/form-data",
        headers=headers,
    )


def saved_files(folder):
    return sorted(path.name for path in folder.glob("locations/*"))


def test_author_uploads_image(db_client, author, auth_header, location_id, upload_folder):
    response = upload(db_client, location_id, auth_header(author))

    assert response.status_code == 200
    url = response.get_json()["location"]["image"]
    assert url.startswith("/api/uploads/locations/") and url.endswith(".png")

    downloaded = db_client.get(url)  # javno, kao <img>
    assert downloaded.status_code == 200
    assert downloaded.data == PNG
    downloaded.close()
    assert db_client.get(f"/api/locations/{location_id}").get_json()["location"]["image"] == url


def test_new_image_replaces_old(db_client, author, auth_header, location_id, upload_folder):
    headers = auth_header(author)
    old_url = upload(db_client, location_id, headers).get_json()["location"]["image"]

    new_url = upload(db_client, location_id, headers, JPG).get_json()["location"]["image"]

    assert saved_files(upload_folder) == [new_url.rsplit("/", 1)[1]]
    assert db_client.get(old_url).status_code == 404


@pytest.mark.parametrize(
    "content, message",
    [
        (b"", "Fajl je prazan."),
        (b"obican tekst", "Dozvoljene su samo slike u formatu JPG, PNG ili WEBP."),
        (PNG + b"x" * MAX_IMAGE_BYTES, "Slika može imati najviše 2 MB."),
    ],
)
def test_invalid_image_is_rejected(db_client, author, auth_header, location_id, upload_folder,
                                   content, message):
    response = upload(db_client, location_id, auth_header(author), content)

    assert response.status_code == 400
    assert response.get_json()["fields"]["image"] == message
    assert saved_files(upload_folder) == []


def test_missing_image_field(db_client, author, auth_header, location_id):
    response = db_client.put(f"/api/locations/{location_id}/image", data={},
                             content_type="multipart/form-data", headers=auth_header(author))

    assert response.status_code == 400


def test_other_author_cannot_upload(db_client, make_user, auth_header, location_id, upload_folder):
    response = upload(db_client, location_id, auth_header(make_user(role=Role.AUTHOR)))

    assert response.status_code == 403
    assert saved_files(upload_folder) == []


def test_fisherman_cannot_upload(db_client, make_user, auth_header, location_id):
    assert upload(db_client, location_id, auth_header(make_user())).status_code == 403


def test_upload_requires_login(db_client, location_id):
    assert upload(db_client, location_id, {}).status_code == 401


def test_upload_to_missing_location(db_client, author, auth_header, upload_folder):
    assert upload(db_client, 999, auth_header(author)).status_code == 404
    assert saved_files(upload_folder) == []


def test_author_removes_image(db_client, author, auth_header, location_id, upload_folder):
    headers = auth_header(author)
    upload(db_client, location_id, headers)

    response = db_client.delete(f"/api/locations/{location_id}/image", headers=headers)

    assert response.status_code == 200
    assert response.get_json()["location"]["image"] is None
    assert saved_files(upload_folder) == []


def test_other_author_cannot_remove_image(db_client, author, make_user, auth_header,
                                          location_id, upload_folder):
    upload(db_client, location_id, auth_header(author))

    response = db_client.delete(f"/api/locations/{location_id}/image",
                                headers=auth_header(make_user(role=Role.AUTHOR)))

    assert response.status_code == 403
    assert len(saved_files(upload_folder)) == 1


def test_deleting_location_deletes_image(db_client, author, auth_header, location_id,
                                         upload_folder):
    headers = auth_header(author)
    upload(db_client, location_id, headers)

    db_client.delete(f"/api/locations/{location_id}", headers=headers)

    assert saved_files(upload_folder) == []
    db.session.expire_all()
    assert Location.query.count() == 0
