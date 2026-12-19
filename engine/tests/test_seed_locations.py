"""Testovi za demo lokacije u `flask seed` (deo C)."""
from app.models import Location, LocationComment, LocationFavorite, LocationRating, User
from app.seed import (
    DEMO_COMMENTS, DEMO_FAVORITES, DEMO_LOCATIONS, DEMO_RATINGS, seed_database,
)


def count_pairs(table):
    return sum(len(users) for _, users in table)


def test_seed_creates_locations_for_every_author(db_app):
    seed_database()

    assert Location.query.count() == len(DEMO_LOCATIONS)
    authors = {location.author.email for location in Location.query.all()}
    assert len(authors) == 3  # sva tri demo autora imaju lokacije
    dunav = Location.query.filter_by(name="Dunav kod Banatske Palanke").one()
    assert dunav.fish_species == ["šaran", "smuđ", "som"]
    assert dunav.night_fishing and dunav.permit_required and not dunav.free


def test_seed_creates_ratings_favorites_and_comments(db_app):
    seed_database()

    assert LocationRating.query.count() == count_pairs(DEMO_RATINGS)
    assert LocationFavorite.query.count() == count_pairs(DEMO_FAVORITES)
    assert LocationComment.query.count() == len(DEMO_COMMENTS)


def test_seed_author_never_rates_own_location(db_app):
    seed_database()

    for rating in LocationRating.query.all():
        assert rating.user_id != rating.location.author_id


def test_seed_locations_visible_through_api(db_client):
    seed_database()

    response = db_client.get("/api/locations")
    assert response.status_code == 200
    by_name = {loc["name"]: loc for loc in response.get_json()["locations"]}
    dunav = by_name["Dunav kod Banatske Palanke"]
    assert dunav["rating_count"] == 4
    assert dunav["average_rating"] == 4.5
    assert dunav["favorite_count"] == 3
    assert dunav["comment_count"] == 2
    # jedna lokacija namerno nema ocena
    assert by_name["Bokokotorski zaliv – Perast"]["average_rating"] is None


def test_seed_twice_does_not_duplicate_locations(db_app):
    seed_database()
    second = seed_database()

    assert second.created == []
    assert Location.query.count() == len(DEMO_LOCATIONS)
    assert LocationRating.query.count() == count_pairs(DEMO_RATINGS)
    assert LocationComment.query.count() == len(DEMO_COMMENTS)


def test_seed_keeps_existing_location_unchanged(db_app):
    seed_database()
    dunav = Location.query.filter_by(name="Dunav kod Banatske Palanke").one()
    dunav.recommended_anglers = 7  # korisnik je izmenio lokaciju posle seed-a
    LocationRating.query.filter_by(location_id=dunav.id).delete()

    seed_database()

    assert Location.query.filter_by(name="Dunav kod Banatske Palanke").one().recommended_anglers == 7
    # obrisane ocene se vraćaju (seed dopunjava ono što fali), lokacija se ne duplira
    assert Location.query.count() == len(DEMO_LOCATIONS)
    assert User.query.filter_by(email="marko.petrovic@ribolov.local").count() == 1
