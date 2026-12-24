"""Testovi za dnevnik ulova (/api/catches i /api/locations/<id>/catches)."""
import io
from datetime import date, timedelta

import pytest

from app.extensions import db
from app.models import Catch, Location, Role
from app.seed import DEMO_CATCHES, seed_database
from tests.test_locations import valid_payload

CATCHES = "/api/catches"
ME = "/api/catches/me"
PNG = b"\x89PNG\r\n\x1a\n" + b"png-sadrzaj"
JPG = b"\xff\xd8\xff" + b"jpg-sadrzaj"


@pytest.fixture(autouse=True)
def upload_folder(db_app, tmp_path, monkeypatch):
    """Testovi pišu u privremeni folder, a ne u engine/uploads."""
    monkeypatch.setitem(db_app.config, "UPLOAD_FOLDER", str(tmp_path))
    return tmp_path


@pytest.fixture
def location_id(db_client, make_user, auth_header):
    author = make_user(role=Role.AUTHOR)
    response = db_client.post("/api/locations", json=valid_payload(), headers=auth_header(author))
    return response.get_json()["location"]["id"]


@pytest.fixture
def fisherman(make_user, auth_header):
    user = make_user()
    return user, auth_header(user)


def payload(location, **overrides):
    data = {
        "location_id": location,
        "species": "som",
        "weight_kg": 12.5,
        "length_cm": 110.0,
        "caught_on": date.today().isoformat(),
    }
    data.update(overrides)
    return data


def log_catch(client, headers, location, **overrides):
    response = client.post(CATCHES, json=payload(location, **overrides), headers=headers)
    assert response.status_code == 201, response.get_json()
    return response.get_json()["catch"]


def upload(client, catch_id, headers, content=PNG):
    return client.put(
        f"{CATCHES}/{catch_id}/image",
        data={"image": (io.BytesIO(content), "slika.png")},
        content_type="multipart/form-data",
        headers=headers,
    )


def saved_files(folder):
    return sorted(path.name for path in folder.glob("catches/*"))


# ---------------------------------------------------------------- beleženje

def test_fisherman_logs_catch(db_client, fisherman, location_id):
    user, headers = fisherman

    response = db_client.post(CATCHES, json=payload(location_id, species="  som "), headers=headers)

    assert response.status_code == 201
    catch = response.get_json()["catch"]
    assert catch["species"] == "som"
    assert catch["weight_kg"] == 12.5
    assert catch["length_cm"] == 110.0
    assert catch["location"]["id"] == location_id
    assert catch["user"]["id"] == user.id
    assert catch["image"] is None
    assert "email" not in catch["user"]


def test_author_can_log_catch_on_own_location(db_client, make_user, auth_header):
    author = make_user(role=Role.AUTHOR)
    headers = auth_header(author)
    created = db_client.post("/api/locations", json=valid_payload(), headers=headers)

    log_catch(db_client, headers, created.get_json()["location"]["id"])


@pytest.mark.parametrize(
    "changes, field",
    [
        ({"species": "   "}, "species"),
        ({"species": "x" * 61}, "species"),
        ({"species": 5}, "species"),
        ({"weight_kg": 0}, "weight_kg"),
        ({"weight_kg": -1}, "weight_kg"),
        ({"weight_kg": 1000}, "weight_kg"),
        ({"weight_kg": "teška"}, "weight_kg"),
        ({"weight_kg": None}, "weight_kg"),
        ({"length_cm": 0}, "length_cm"),
        ({"length_cm": 1000}, "length_cm"),
        ({"length_cm": "duga"}, "length_cm"),
        ({"caught_on": (date.today() + timedelta(days=1)).isoformat()}, "caught_on"),
        ({"caught_on": "21.12.2026"}, "caught_on"),
        ({"location_id": "1"}, "location_id"),
        ({"location_id": 999999}, "location_id"),
        ({"user_id": 1}, "user_id"),
        ({"image": "/api/uploads/catches/x.png"}, "image"),
    ],
)
def test_invalid_catch_returns_400(db_client, fisherman, location_id, changes, field):
    response = db_client.post(CATCHES, json=payload(location_id, **changes), headers=fisherman[1])

    assert response.status_code == 400
    assert field in response.get_json()["fields"]
    assert Catch.query.count() == 0


@pytest.mark.parametrize("missing", ["location_id", "species", "weight_kg", "length_cm", "caught_on"])
def test_missing_field_returns_400(db_client, fisherman, location_id, missing):
    body = payload(location_id)
    del body[missing]

    response = db_client.post(CATCHES, json=body, headers=fisherman[1])

    assert response.status_code == 400
    assert missing in response.get_json()["fields"]


def test_catch_without_json_returns_400(db_client, fisherman):
    assert db_client.post(CATCHES, data="x", headers=fisherman[1]).status_code == 400


def test_catch_requires_login(db_client, location_id):
    assert db_client.post(CATCHES, json=payload(location_id)).status_code == 401
    assert db_client.get(ME).status_code == 401


# -------------------------------------------------------------- moji ulovi

def test_my_catches_are_only_mine_newest_first(db_client, make_user, auth_header, location_id):
    me, other = make_user(), make_user()
    old = log_catch(db_client, auth_header(me), location_id,
                    caught_on=(date.today() - timedelta(days=5)).isoformat())
    new = log_catch(db_client, auth_header(me), location_id)
    log_catch(db_client, auth_header(other), location_id)

    response = db_client.get(ME, headers=auth_header(me))

    assert [c["id"] for c in response.get_json()["catches"]] == [new["id"], old["id"]]


# ------------------------------------------------- ulovi i rekord na lokaciji

def test_location_catches_are_public_with_record(db_client, make_user, auth_header, location_id):
    light = log_catch(db_client, auth_header(make_user()), location_id, weight_kg=2.0)
    heavy = log_catch(db_client, auth_header(make_user()), location_id, weight_kg=18.4)
    log_catch(db_client, auth_header(make_user()), location_id, weight_kg=7.0)

    response = db_client.get(f"/api/locations/{location_id}/catches")  # bez tokena

    assert response.status_code == 200
    body = response.get_json()
    assert len(body["catches"]) == 3
    assert body["record"]["id"] == heavy["id"]
    assert body["record"]["id"] != light["id"]


def test_record_tie_goes_to_earlier_entry(db_client, make_user, auth_header, location_id):
    first = log_catch(db_client, auth_header(make_user()), location_id, weight_kg=5.0)
    log_catch(db_client, auth_header(make_user()), location_id, weight_kg=5.0)

    body = db_client.get(f"/api/locations/{location_id}/catches").get_json()

    assert body["record"]["id"] == first["id"]


def test_location_without_catches(db_client, location_id):
    response = db_client.get(f"/api/locations/{location_id}/catches")

    assert response.get_json() == {"catches": [], "record": None}


def test_catches_of_missing_location_returns_404(db_client):
    assert db_client.get("/api/locations/999/catches").status_code == 404


def test_catches_of_other_location_are_not_mixed(db_client, make_user, auth_header, location_id):
    author = make_user(role=Role.AUTHOR)
    other = db_client.post("/api/locations", json=valid_payload(name="Druga"),
                           headers=auth_header(author)).get_json()["location"]["id"]
    log_catch(db_client, auth_header(make_user()), other)

    body = db_client.get(f"/api/locations/{location_id}/catches").get_json()

    assert body == {"catches": [], "record": None}


# ------------------------------------------------------------------- izmena

def test_owner_updates_catch_partially(db_client, fisherman, location_id):
    _, headers = fisherman
    catch = log_catch(db_client, headers, location_id)

    response = db_client.patch(f"{CATCHES}/{catch['id']}",
                               json={"weight_kg": 13.25, "species": "šaran"}, headers=headers)

    assert response.status_code == 200
    body = response.get_json()["catch"]
    assert body["weight_kg"] == 13.25
    assert body["species"] == "šaran"
    assert body["length_cm"] == 110.0  # ostalo je nepromenjeno


@pytest.mark.parametrize(
    "changes, field",
    [
        ({"weight_kg": 0}, "weight_kg"),
        ({"species": ""}, "species"),
        ({"caught_on": "2999-01-01"}, "caught_on"),
        ({"location_id": 1}, "location_id"),  # ulov se ne seli na drugu lokaciju
        ({"user_id": 1}, "user_id"),
    ],
)
def test_invalid_update_returns_400(db_client, fisherman, location_id, changes, field):
    _, headers = fisherman
    catch = log_catch(db_client, headers, location_id)

    response = db_client.patch(f"{CATCHES}/{catch['id']}", json=changes, headers=headers)

    assert response.status_code == 400
    assert field in response.get_json()["fields"]


def test_update_without_changes_returns_400(db_client, fisherman, location_id):
    _, headers = fisherman
    catch = log_catch(db_client, headers, location_id)

    assert db_client.patch(f"{CATCHES}/{catch['id']}", json={}, headers=headers).status_code == 400


def test_others_cannot_update_or_delete_catch(db_client, make_user, auth_header, fisherman, location_id):
    catch = log_catch(db_client, fisherman[1], location_id)
    for stranger in (make_user(), make_user(role=Role.AUTHOR), make_user(role=Role.ADMIN)):
        headers = auth_header(stranger)

        patched = db_client.patch(f"{CATCHES}/{catch['id']}", json={"species": "x"}, headers=headers)
        deleted = db_client.delete(f"{CATCHES}/{catch['id']}", headers=headers)

        assert patched.status_code == 403
        assert deleted.status_code == 403
    assert db.session.get(Catch, catch["id"]).species == "som"


def test_missing_catch_returns_404(db_client, fisherman):
    _, headers = fisherman

    assert db_client.patch(f"{CATCHES}/999", json={"species": "x"}, headers=headers).status_code == 404
    assert db_client.delete(f"{CATCHES}/999", headers=headers).status_code == 404


def test_update_and_delete_require_login(db_client, fisherman, location_id):
    catch = log_catch(db_client, fisherman[1], location_id)

    assert db_client.patch(f"{CATCHES}/{catch['id']}", json={"species": "x"}).status_code == 401
    assert db_client.delete(f"{CATCHES}/{catch['id']}").status_code == 401


# ------------------------------------------------------------------ brisanje

def test_owner_deletes_catch(db_client, fisherman, location_id):
    _, headers = fisherman
    catch = log_catch(db_client, headers, location_id)

    response = db_client.delete(f"{CATCHES}/{catch['id']}", headers=headers)

    assert response.status_code == 200
    assert db_client.get(ME, headers=headers).get_json() == {"catches": []}


def test_deleting_location_deletes_its_catches(db_client, fisherman, location_id):
    log_catch(db_client, fisherman[1], location_id)

    db.session.delete(db.session.get(Location, location_id))
    db.session.commit()

    assert Catch.query.count() == 0


# --------------------------------------------------------------------- slika

def test_owner_uploads_and_downloads_image(db_client, fisherman, location_id, upload_folder):
    _, headers = fisherman
    catch = log_catch(db_client, headers, location_id)

    response = upload(db_client, catch["id"], headers)

    assert response.status_code == 200
    url = response.get_json()["catch"]["image"]
    assert url.startswith("/api/uploads/catches/")
    downloaded = db_client.get(url)  # bez tokena, kao <img>
    assert downloaded.status_code == 200
    assert downloaded.data == PNG
    downloaded.close()


def test_new_image_replaces_old_one(db_client, fisherman, location_id, upload_folder):
    _, headers = fisherman
    catch = log_catch(db_client, headers, location_id)
    upload(db_client, catch["id"], headers)

    new_url = upload(db_client, catch["id"], headers, JPG).get_json()["catch"]["image"]

    assert saved_files(upload_folder) == [new_url.rsplit("/", 1)[1]]


@pytest.mark.parametrize("content", [b"", b"ovo nije slika", b"GIF89a...."])
def test_invalid_image_returns_400(db_client, fisherman, location_id, upload_folder, content):
    _, headers = fisherman
    catch = log_catch(db_client, headers, location_id)

    response = upload(db_client, catch["id"], headers, content)

    assert response.status_code == 400
    assert "image" in response.get_json()["fields"]
    assert saved_files(upload_folder) == []


def test_missing_image_field_returns_400(db_client, fisherman, location_id):
    _, headers = fisherman
    catch = log_catch(db_client, headers, location_id)

    assert db_client.put(f"{CATCHES}/{catch['id']}/image", headers=headers).status_code == 400


def test_other_user_cannot_change_image(db_client, make_user, auth_header, fisherman, location_id,
                                        upload_folder):
    catch = log_catch(db_client, fisherman[1], location_id)
    stranger = auth_header(make_user())

    assert upload(db_client, catch["id"], stranger).status_code == 403
    assert db_client.delete(f"{CATCHES}/{catch['id']}/image", headers=stranger).status_code == 403
    assert saved_files(upload_folder) == []


def test_image_upload_to_missing_catch_returns_404(db_client, fisherman):
    assert upload(db_client, 999, fisherman[1]).status_code == 404


def test_owner_removes_image(db_client, fisherman, location_id, upload_folder):
    _, headers = fisherman
    catch = log_catch(db_client, headers, location_id)
    upload(db_client, catch["id"], headers)

    response = db_client.delete(f"{CATCHES}/{catch['id']}/image", headers=headers)

    assert response.status_code == 200
    assert response.get_json()["catch"]["image"] is None
    assert saved_files(upload_folder) == []


def test_deleting_catch_deletes_image(db_client, fisherman, location_id, upload_folder):
    _, headers = fisherman
    catch = log_catch(db_client, headers, location_id)
    upload(db_client, catch["id"], headers)

    db_client.delete(f"{CATCHES}/{catch['id']}", headers=headers)

    assert saved_files(upload_folder) == []


# ------------------------------------------- brisanje korisnika (slike ulova)

def test_deleting_user_deletes_his_catches_and_images(
    db_client, make_user, auth_header, location_id, upload_folder
):
    admin = auth_header(make_user(role=Role.ADMIN))
    victim = make_user()
    mine = log_catch(db_client, auth_header(victim), location_id)
    upload(db_client, mine["id"], auth_header(victim))
    keeper = make_user()
    kept = log_catch(db_client, auth_header(keeper), location_id)
    kept_url = upload(db_client, kept["id"], auth_header(keeper)).get_json()["catch"]["image"]

    response = db_client.delete(f"/api/admin/users/{victim.id}", headers=admin)

    assert response.status_code == 200
    assert Catch.query.count() == 1
    assert saved_files(upload_folder) == [kept_url.rsplit("/", 1)[1]]


def test_deleting_author_deletes_catches_on_his_locations_and_images(
    db_client, make_user, auth_header, upload_folder
):
    admin = auth_header(make_user(role=Role.ADMIN))
    author = make_user(role=Role.AUTHOR)
    created = db_client.post("/api/locations", json=valid_payload(), headers=auth_header(author))
    location = created.get_json()["location"]["id"]
    angler = make_user()
    catch = log_catch(db_client, auth_header(angler), location)
    upload(db_client, catch["id"], auth_header(angler))
    assert len(saved_files(upload_folder)) == 1

    db_client.delete(f"/api/admin/users/{author.id}", headers=admin)

    assert Catch.query.count() == 0  # ulov tuđeg korisnika nestaje sa lokacijom
    assert saved_files(upload_folder) == []


# ---------------------------------------------------------------------- seed

def test_seed_creates_catches_and_is_repeatable(db_app):
    seed_database()
    second = seed_database()

    assert Catch.query.count() == len(DEMO_CATCHES)
    assert second.created == []
    assert all(catch.weight_kg > 0 and catch.length_cm > 0 for catch in Catch.query.all())


def test_seed_record_is_heaviest_catch(db_client):
    seed_database()
    tisa = next(loc for loc in db_client.get("/api/locations").get_json()["locations"]
                if loc["name"] == "Tisa kod Titela")

    body = db_client.get(f"/api/locations/{tisa['id']}/catches").get_json()

    assert body["record"]["species"] == "som"
    assert body["record"]["weight_kg"] == 18.4
