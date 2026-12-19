"""Testovi ruta /api/locations: pregled, dodavanje, izmena i brisanje."""
import pytest

from app.extensions import db
from app.models import Location, LocationFish, Role

URL = "/api/locations"


def valid_payload(**overrides):
    data = {
        "name": "Dunav kod Banatske Palanke",
        "latitude": 44.8234,
        "longitude": 21.3412,
        "water_type": "river",
        "fish_species": ["šaran", "smuđ"],
        "season": "proleće i jesen",
        "time_of_day": "rano jutro",
        "trip_duration": "pola dana",
        "difficulty": "intermediate",
        "recommended_anglers": 2,
        "equipment": "feeder štap, crvi",
        "technique": "zabaciti uz ivicu matice",
        "night_fishing": True,
    }
    data.update(overrides)
    return data


@pytest.fixture
def author(make_user):
    return make_user(role=Role.AUTHOR)


@pytest.fixture
def create(db_client, auth_header):
    """create(user, **izmene) -> odgovor na POST /api/locations."""
    def _create(user, **overrides):
        return db_client.post(URL, json=valid_payload(**overrides), headers=auth_header(user))
    return _create


# ------------------------------------------------------------ dodavanje

def test_author_creates_location(db_client, author, create):
    response = create(author)

    assert response.status_code == 201
    location = response.get_json()["location"]
    assert location["name"] == "Dunav kod Banatske Palanke"
    assert location["latitude"] == pytest.approx(44.8234)
    assert location["fish_species"] == ["šaran", "smuđ"]
    assert location["water_type"] == "river"
    assert location["difficulty"] == "intermediate"
    assert location["night_fishing"] is True
    assert location["free"] is False  # nije poslato → false
    assert location["image"] is None
    assert location["author"] == {
        "id": author.id, "first_name": author.first_name,
        "last_name": author.last_name, "profile_image": None,
    }
    assert Location.query.one().author_id == author.id


def test_create_trims_whitespace(db_client, author, create):
    response = create(author, name="  Tisa  ", fish_species=["  som "])

    location = response.get_json()["location"]
    assert location["name"] == "Tisa"
    assert location["fish_species"] == ["som"]


def test_create_requires_login(db_client):
    assert db_client.post(URL, json=valid_payload()).status_code == 401


@pytest.mark.parametrize("role", [Role.FISHERMAN, Role.ADMIN])
def test_only_author_can_create(db_client, make_user, create, role):
    response = create(make_user(role=role))

    assert response.status_code == 403
    assert Location.query.count() == 0


@pytest.mark.parametrize(
    "field, value",
    [
        ("name", ""), ("name", "   "), ("name", "x" * 121), ("name", None),
        ("latitude", 90.01), ("latitude", -90.5), ("latitude", "sever"), ("latitude", None),
        ("latitude", True),
        ("longitude", 180.5), ("longitude", -181),
        ("water_type", "bara"),
        ("fish_species", []), ("fish_species", "šaran"), ("fish_species", [""]),
        ("fish_species", ["šaran", "Šaran"]), ("fish_species", [f"riba{i}" for i in range(11)]),
        ("difficulty", "lako"),
        ("recommended_anglers", 0), ("recommended_anglers", 51),
        ("recommended_anglers", 2.5), ("recommended_anglers", "2"),
        ("equipment", ""), ("technique", "x" * 2001),
        ("free", "možda"),
    ],
)
def test_create_rejects_invalid_field(db_client, author, create, field, value):
    response = create(author, **{field: value})

    assert response.status_code == 400
    assert field in response.get_json()["fields"]
    assert Location.query.count() == 0


@pytest.mark.parametrize("field", ["name", "latitude", "longitude", "water_type", "fish_species",
                                   "season", "time_of_day", "trip_duration", "difficulty",
                                   "recommended_anglers", "equipment", "technique"])
def test_create_requires_field(db_client, author, auth_header, field):
    payload = valid_payload()
    del payload[field]

    response = db_client.post(URL, json=payload, headers=auth_header(author))

    assert response.status_code == 400
    assert response.get_json()["fields"][field] == "Obavezno polje."


def test_create_fish_that_database_sees_as_same(db_client, author, create):
    # Baza ne razlikuje "s" i "š" u poređenju, pa ih unique odbija; odgovor je 400, ne 500.
    response = create(author, fish_species=["saran", "šaran"])

    assert response.status_code == 400
    assert "fish_species" in response.get_json()["fields"]
    assert Location.query.count() == 0


def test_create_accepts_coordinate_limits(db_client, author, create):
    assert create(author, latitude=-90, longitude=180).status_code == 201


def test_create_rejects_unknown_field(db_client, author, create, make_user):
    other = make_user(role=Role.AUTHOR)

    response = create(author, author_id=other.id)

    assert response.status_code == 400
    assert "author_id" in response.get_json()["fields"]


def test_create_rejects_non_json_body(db_client, author, auth_header):
    response = db_client.post(URL, data="nije json", headers=auth_header(author))

    assert response.status_code == 400
    assert "error" in response.get_json()


# ------------------------------------------------------------ pregled

def test_list_is_public_and_newest_first(db_client, author, create):
    create(author, name="Prva")
    create(author, name="Druga")

    response = db_client.get(URL)

    assert response.status_code == 200
    assert [loc["name"] for loc in response.get_json()["locations"]] == ["Druga", "Prva"]


def test_list_empty(db_client):
    assert db_client.get(URL).get_json() == {"locations": []}


def test_list_filters(db_client, author, make_user, create):
    other = make_user(role=Role.AUTHOR)
    create(author, name="Dunav kod Smedereva", water_type="river", difficulty="beginner",
           fish_species=["šaran"])
    create(author, name="Palićko jezero", water_type="lake", difficulty="advanced",
           fish_species=["som", "smuđ"])
    create(other, name="Kanal DTD", water_type="canal", difficulty="beginner",
           fish_species=["smuđ"])

    def names(query):
        response = db_client.get(f"{URL}?{query}")
        assert response.status_code == 200
        return sorted(loc["name"] for loc in response.get_json()["locations"])

    assert names("q=dunav") == ["Dunav kod Smedereva"]
    assert names("water_type=lake") == ["Palićko jezero"]
    assert names("difficulty=beginner") == ["Dunav kod Smedereva", "Kanal DTD"]
    assert names(f"author_id={other.id}") == ["Kanal DTD"]
    assert names("fish=smuđ") == ["Kanal DTD", "Palićko jezero"]
    assert names("difficulty=beginner&fish=smuđ") == ["Kanal DTD"]
    assert names("q=%25") == []  # % se traži kao znak, a ne kao "bilo šta"


@pytest.mark.parametrize("query", ["water_type=bara", "difficulty=lako", "author_id=abc", "author_id=²"])
def test_list_rejects_invalid_filter(db_client, query):
    assert db_client.get(f"{URL}?{query}").status_code == 400


def test_get_location(db_client, author, create):
    location_id = create(author).get_json()["location"]["id"]

    response = db_client.get(f"{URL}/{location_id}")

    assert response.status_code == 200
    assert response.get_json()["location"]["id"] == location_id


def test_get_missing_location(db_client):
    response = db_client.get(f"{URL}/999")

    assert response.status_code == 404
    assert response.get_json() == {"error": "Lokacija ne postoji."}


# ------------------------------------------------------------ izmena

def test_author_updates_own_location(db_client, author, create, auth_header):
    location_id = create(author).get_json()["location"]["id"]

    response = db_client.patch(
        f"{URL}/{location_id}",
        json={"name": "Novi naziv", "free": True, "fish_species": ["smuđ", "som"]},
        headers=auth_header(author),
    )

    assert response.status_code == 200
    location = response.get_json()["location"]
    assert location["name"] == "Novi naziv"
    assert location["free"] is True
    assert location["night_fishing"] is True  # nije poslato → ostaje isto
    assert location["fish_species"] == ["smuđ", "som"]
    assert LocationFish.query.count() == 2  # "šaran" je obrisan, "smuđ" je zadržan


def test_update_can_change_only_letter_case_of_fish(db_client, author, create, auth_header):
    location_id = create(author, fish_species=["šaran"]).get_json()["location"]["id"]

    response = db_client.patch(f"{URL}/{location_id}", json={"fish_species": ["Šaran"]},
                               headers=auth_header(author))

    assert response.status_code == 200
    assert response.get_json()["location"]["fish_species"] == ["Šaran"]


@pytest.mark.parametrize("old, new", [("saran", "šaran"), ("smud", "Smuđ"), ("štuka", "stuka")])
def test_update_can_fix_diacritics_in_fish(db_client, author, create, auth_header, old, new):
    # Baza ne razlikuje kvačice, pa ispravka mora da promeni isti red, a ne da doda novi.
    location_id = create(author, fish_species=[old, "som"]).get_json()["location"]["id"]

    response = db_client.patch(f"{URL}/{location_id}", json={"fish_species": [new, "som"]},
                               headers=auth_header(author))

    assert response.status_code == 200
    assert response.get_json()["location"]["fish_species"] == [new, "som"]


def test_other_author_cannot_update(db_client, author, make_user, create, auth_header):
    location_id = create(author).get_json()["location"]["id"]
    other = make_user(role=Role.AUTHOR)

    response = db_client.patch(f"{URL}/{location_id}", json={"name": "Moja"},
                               headers=auth_header(other))

    assert response.status_code == 403
    db.session.expire_all()
    assert db.session.get(Location, location_id).name == "Dunav kod Banatske Palanke"


@pytest.mark.parametrize("role", [Role.FISHERMAN, Role.ADMIN])
def test_non_author_role_cannot_update(db_client, author, make_user, create, auth_header, role):
    location_id = create(author).get_json()["location"]["id"]

    response = db_client.patch(f"{URL}/{location_id}", json={"name": "X"},
                               headers=auth_header(make_user(role=role)))

    assert response.status_code == 403


@pytest.mark.parametrize(
    "body",
    [{"latitude": 100}, {"name": ""}, {"fish_species": []}, {"name": None}, {"author_id": 5}],
)
def test_update_rejects_invalid_data(db_client, author, create, auth_header, body):
    location_id = create(author).get_json()["location"]["id"]

    response = db_client.patch(f"{URL}/{location_id}", json=body, headers=auth_header(author))

    assert response.status_code == 400
    assert set(body) <= set(response.get_json()["fields"])


def test_update_with_empty_body(db_client, author, create, auth_header):
    location_id = create(author).get_json()["location"]["id"]

    response = db_client.patch(f"{URL}/{location_id}", json={}, headers=auth_header(author))

    assert response.status_code == 400
    assert response.get_json() == {"error": "Nema podataka za izmenu."}


def test_update_missing_location(db_client, author, auth_header):
    response = db_client.patch(f"{URL}/999", json={"name": "X"}, headers=auth_header(author))

    assert response.status_code == 404


# ------------------------------------------------------------ brisanje

def test_author_deletes_own_location(db_client, author, create, auth_header):
    location_id = create(author).get_json()["location"]["id"]

    response = db_client.delete(f"{URL}/{location_id}", headers=auth_header(author))

    assert response.status_code == 200
    assert Location.query.count() == 0
    assert LocationFish.query.count() == 0
    assert db_client.get(f"{URL}/{location_id}").status_code == 404


def test_other_author_cannot_delete(db_client, author, make_user, create, auth_header):
    location_id = create(author).get_json()["location"]["id"]

    response = db_client.delete(f"{URL}/{location_id}",
                                headers=auth_header(make_user(role=Role.AUTHOR)))

    assert response.status_code == 403
    assert Location.query.count() == 1


def test_delete_requires_login(db_client, author, create):
    location_id = create(author).get_json()["location"]["id"]

    assert db_client.delete(f"{URL}/{location_id}").status_code == 401


def test_delete_missing_location(db_client, author, auth_header):
    assert db_client.delete(f"{URL}/999", headers=auth_header(author)).status_code == 404
