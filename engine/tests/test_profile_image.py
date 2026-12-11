"""Testovi za sliku profila (PUT /api/users/me/image i GET /api/uploads/...)."""
import io

import pytest

from app.services.image_service import MAX_IMAGE_BYTES

IMAGE = "/api/users/me/image"

PNG = b"\x89PNG\r\n\x1a\n" + b"png-sadrzaj"
JPG = b"\xff\xd8\xff" + b"jpg-sadrzaj"
WEBP = b"RIFF\x00\x00\x00\x00WEBP" + b"webp-sadrzaj"


@pytest.fixture(autouse=True)
def upload_folder(db_app, tmp_path, monkeypatch):
    """Testovi pišu u privremeni folder, a ne u engine/uploads."""
    monkeypatch.setitem(db_app.config, "UPLOAD_FOLDER", str(tmp_path))
    return tmp_path


def upload(client, headers, content, filename="slika.png"):
    return client.put(
        IMAGE,
        data={"image": (io.BytesIO(content), filename)},
        content_type="multipart/form-data",
        headers=headers,
    )


def saved_files(folder):
    return sorted(path.name for path in folder.glob("profiles/*"))


@pytest.mark.parametrize("content, extension", [(PNG, "png"), (JPG, "jpg"), (WEBP, "webp")])
def test_upload_and_download_image(
    db_client, make_user, auth_header, upload_folder, content, extension
):
    response = upload(db_client, auth_header(make_user()), content)

    assert response.status_code == 200
    url = response.get_json()["user"]["profile_image"]
    assert url.startswith("/api/uploads/profiles/")
    assert url.endswith(f".{extension}")

    downloaded = db_client.get(url)  # bez tokena, kao <img>
    assert downloaded.status_code == 200
    assert downloaded.data == content
    assert downloaded.headers["X-Content-Type-Options"] == "nosniff"
    downloaded.close()


def test_new_image_replaces_old_one(db_client, make_user, auth_header, upload_folder):
    headers = auth_header(make_user())
    old_url = upload(db_client, headers, PNG).get_json()["user"]["profile_image"]

    new_url = upload(db_client, headers, JPG).get_json()["user"]["profile_image"]

    assert saved_files(upload_folder) == [new_url.rsplit("/", 1)[1]]
    assert db_client.get(old_url).status_code == 404


def test_client_filename_is_ignored(db_client, make_user, auth_header, upload_folder):
    response = upload(db_client, auth_header(make_user()), PNG, "../../zlo.exe")

    url = response.get_json()["user"]["profile_image"]
    assert "zlo" not in url
    assert url.endswith(".png")


@pytest.mark.parametrize(
    "content",
    [b"", b"ovo nije slika", b"GIF89a....", PNG + b"x" * MAX_IMAGE_BYTES],
    ids=["prazan", "tekst", "gif", "veca-od-2MB"],
)
def test_invalid_image_returns_400(db_client, make_user, auth_header, upload_folder, content):
    response = upload(db_client, auth_header(make_user()), content)

    assert response.status_code == 400
    assert "image" in response.get_json()["fields"]
    assert saved_files(upload_folder) == []


def test_huge_request_returns_413(db_client, make_user, auth_header, db_app):
    too_big = PNG + b"x" * db_app.config["MAX_CONTENT_LENGTH"]

    response = upload(db_client, auth_header(make_user()), too_big)

    assert response.status_code == 413
    assert "error" in response.get_json()


def test_missing_file_returns_400(db_client, make_user, auth_header):
    response = db_client.put(IMAGE, headers=auth_header(make_user()))

    assert response.status_code == 400


def test_upload_without_token_returns_401(db_client, upload_folder):
    assert upload(db_client, {}, PNG).status_code == 401
    assert saved_files(upload_folder) == []


@pytest.mark.parametrize(
    "url",
    [
        "/api/uploads/profiles/nepostojeca.png",
        "/api/uploads/profiles/..%2F..%2Fconfig.py",
        "/api/uploads/nesto/slika.png",
    ],
)
def test_unknown_image_returns_404(db_client, url):
    assert db_client.get(url).status_code == 404
