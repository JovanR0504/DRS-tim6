"""Poslovna logika ocena lokacija (1–5, jedna ocena po korisniku i lokaciji)."""
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models import Location, LocationRating, User
from app.services.location_service import get_location


class OwnLocationRatingError(Exception):
    """Autor pokušava da oceni sopstvenu lokaciju (zabranjeno – odgovor asistenata)."""


class RatingNotFoundError(Exception):
    """Korisnik nije ocenio ovu lokaciju."""


def _find(location_id: int, user: User) -> LocationRating | None:
    return LocationRating.query.filter_by(location_id=location_id, user_id=user.id).first()


def my_rating(location_id: int, user: User) -> int | None:
    """Ocena prijavljenog korisnika za lokaciju, ili None ako je nije ocenio."""
    get_location(location_id)  # 404 ako lokacija ne postoji
    rating = _find(location_id, user)
    return rating.value if rating else None


def rate(location_id: int, user: User, value: int) -> Location:
    """Daje novu ocenu ili menja postojeću. Vraća lokaciju sa osveženim prosekom."""
    location = get_location(location_id)
    if location.author_id == user.id:
        raise OwnLocationRatingError()

    rating = _find(location_id, user)
    if rating is None:
        db.session.add(LocationRating(location=location, user=user, value=value))
    else:
        rating.value = value
    try:
        db.session.commit()
    except IntegrityError:
        # Dva istovremena zahteva istog korisnika: drugi naleti na unique ograničenje,
        # pa samo menja ocenu koju je prvi upravo upisao.
        db.session.rollback()
        _find(location_id, user).value = value
        db.session.commit()

    db.session.refresh(location)  # prosek i broj ocena računa baza
    return location


def remove_rating(location_id: int, user: User) -> Location:
    """Povlači ocenu korisnika. Vraća lokaciju sa osveženim prosekom."""
    location = get_location(location_id)
    rating = _find(location_id, user)
    if rating is None:
        raise RatingNotFoundError()
    db.session.delete(rating)
    db.session.commit()
    db.session.refresh(location)
    return location
