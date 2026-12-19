"""Poslovna logika omiljenih lokacija."""
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models import Location, LocationFavorite, User
from app.services.location_service import get_location


class OwnLocationFavoriteError(Exception):
    """Autor dodaje sopstvenu lokaciju u omiljene.

    Specifikacija: "Ostali korisnici mogu da ... je dodaju u listu omiljenih". Zabranjeno je
    i zato što broj omiljenih utiče na listu najpopularnijih lokacija (kao i ocena).
    """


def _find(location_id: int, user: User) -> LocationFavorite | None:
    return LocationFavorite.query.filter_by(location_id=location_id, user_id=user.id).first()


def is_favorite(location_id: int, user: User) -> bool:
    get_location(location_id)  # 404 ako lokacija ne postoji
    return _find(location_id, user) is not None


def add_favorite(location_id: int, user: User) -> Location:
    """Dodaje lokaciju u omiljene. Ako je već tu, ne radi ništa (ponovni klik nije greška)."""
    location = get_location(location_id)
    if location.author_id == user.id:
        raise OwnLocationFavoriteError()

    if _find(location_id, user) is None:
        db.session.add(LocationFavorite(location=location, user=user))
        try:
            db.session.commit()
        except IntegrityError:
            # Dva istovremena zahteva: drugi naleti na unique – lokacija je ionako dodata.
            db.session.rollback()

    db.session.refresh(location)  # novi broj omiljenih računa baza
    return location


def remove_favorite(location_id: int, user: User) -> Location:
    """Uklanja lokaciju iz omiljenih. Ako nije bila tu, ne radi ništa."""
    location = get_location(location_id)
    favorite = _find(location_id, user)
    if favorite is not None:
        db.session.delete(favorite)
        db.session.commit()
    db.session.refresh(location)
    return location


def my_favorites(user: User) -> list[Location]:
    """Omiljene lokacije korisnika, poslednje dodata prva."""
    return (
        Location.query.join(LocationFavorite, LocationFavorite.location_id == Location.id)
        .filter(LocationFavorite.user_id == user.id)
        .order_by(LocationFavorite.created_at.desc(), LocationFavorite.id.desc())
        .all()
    )
