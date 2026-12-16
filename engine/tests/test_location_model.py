"""Testovi modela Location i LocationFish."""
import pytest
from sqlalchemy.exc import IntegrityError, OperationalError

from app.extensions import db
from app.models import Difficulty, Location, LocationFish, Role, WaterType
from app.services import admin_service


def _location(author, **overrides):
    """Ispravna lokacija; pojedinačna polja se menjaju preko overrides."""
    data = dict(
        author=author,
        name="Dunav kod Banatske Palanke",
        latitude=44.8234,
        longitude=21.3412,
        water_type=WaterType.RIVER,
        season="proleće i jesen",
        time_of_day="rano jutro",
        trip_duration="pola dana",
        difficulty=Difficulty.INTERMEDIATE,
        recommended_anglers=2,
        equipment="feeder štap, crvi",
        technique="zabaciti uz ivicu matice",
    )
    fish = overrides.pop("fish_species", ["šaran", "smuđ"])
    data.update(overrides)
    location = Location(**data)
    location.fish_species = fish
    return location


# ------------------------------------------------------------ bez baze

def test_enum_values_match_database_values():
    assert [w.value for w in WaterType] == ["river", "lake", "canal", "sea", "gravel_pit", "other"]
    assert [d.value for d in Difficulty] == ["beginner", "intermediate", "advanced"]


def test_fish_species_setter_replaces_list(app):
    location = Location()
    location.fish_species = ["šaran", "som"]
    assert location.fish_species == ["šaran", "som"]

    location.fish_species = ["smuđ"]
    assert location.fish_species == ["smuđ"]


# ------------------------------------------------------------ sa bazom

def test_location_is_saved_with_fish_and_defaults(db_app, make_user):
    author = make_user(role=Role.AUTHOR)
    db.session.add(_location(author))
    db.session.commit()

    saved = Location.query.one()
    assert saved.author_id == author.id
    assert saved.fish_species == ["šaran", "smuđ"]
    assert saved.latitude == pytest.approx(44.8234)
    assert isinstance(saved.latitude, float)  # ide direktno u JSON
    assert saved.image is None
    # oznake su podrazumevano isključene
    assert not any([saved.night_fishing, saved.free, saved.kid_friendly, saved.permit_required])
    assert saved.created_at is not None and saved.updated_at is not None
    assert author.locations == [saved]


def test_updated_at_changes_on_update(db_app, make_user):
    location = _location(make_user(role=Role.AUTHOR))
    db.session.add(location)
    db.session.commit()
    created = location.updated_at

    location.name = "Novi naziv"
    db.session.commit()

    assert location.updated_at >= created
    assert location.created_at <= location.updated_at


@pytest.mark.parametrize(
    "field, value",
    [("latitude", 90.5), ("latitude", -91), ("longitude", 180.5), ("longitude", -181),
     ("recommended_anglers", 0)],
)
def test_database_rejects_invalid_values(db_app, make_user, field, value):
    db.session.add(_location(make_user(role=Role.AUTHOR), **{field: value}))
    # CHECK ograničenje u bazi (ili opseg kolone) odbija vrednost.
    with pytest.raises((IntegrityError, OperationalError)):
        db.session.commit()
    db.session.rollback()


def test_coordinate_limits_are_allowed(db_app, make_user):
    author = make_user(role=Role.AUTHOR)
    db.session.add(_location(author, latitude=-90, longitude=-180))
    db.session.add(_location(author, latitude=90, longitude=180))
    db.session.commit()

    assert Location.query.count() == 2


def test_same_fish_twice_on_location_is_rejected(db_app, make_user):
    db.session.add(_location(make_user(role=Role.AUTHOR), fish_species=["šaran", "šaran"]))
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_deleting_location_deletes_its_fish(db_app, make_user):
    location = _location(make_user(role=Role.AUTHOR))
    db.session.add(location)
    db.session.commit()

    db.session.delete(location)
    db.session.commit()

    assert Location.query.count() == 0
    assert LocationFish.query.count() == 0


def test_deleting_author_deletes_locations_and_fish(db_app, make_user):
    """Dogovor sa B: admin briše autora → baza briše i njegove lokacije (CASCADE)."""
    author = make_user(role=Role.AUTHOR)
    other = make_user(role=Role.AUTHOR)
    db.session.add_all([_location(author), _location(other, name="Tuđa lokacija")])
    db.session.commit()
    author_id = author.id

    admin_service.delete_user(author_id)
    db.session.expire_all()

    remaining = Location.query.all()
    assert [loc.name for loc in remaining] == ["Tuđa lokacija"]
    assert LocationFish.query.count() == 2  # ostale su samo ribe tuđe lokacije
