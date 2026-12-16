"""Poslovna logika ribolovnih lokacija: pregled, dodavanje, izmena i brisanje."""
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models import Location, LocationFish, User
from app.services import image_service


class LocationNotFoundError(Exception):
    """Lokacija sa tim ID-jem ne postoji."""


class NotLocationAuthorError(Exception):
    """Lokaciju menja ili briše neko ko nije njen autor."""


class DuplicateFishError(Exception):
    """Baza je odbila ribe kao iste (npr. "saran" i "šaran" – baza ne razlikuje kvačice)."""


def list_locations(filters: dict) -> list[Location]:
    """Lokacije, najnovije prve. Filteri su već provereni u ruti; svi su opcioni."""
    query = Location.query
    if filters.get("q"):
        query = query.filter(Location.name.contains(filters["q"], autoescape=True))
    if filters.get("water_type"):
        query = query.filter(Location.water_type == filters["water_type"])
    if filters.get("difficulty"):
        query = query.filter(Location.difficulty == filters["difficulty"])
    if filters.get("author_id"):
        query = query.filter(Location.author_id == filters["author_id"])
    if filters.get("fish"):
        # Lokacije koje među ciljnim ribama imaju traženu vrstu.
        query = query.filter(Location.fish.any(LocationFish.species == filters["fish"]))
    return query.order_by(Location.created_at.desc(), Location.id.desc()).all()


def get_location(location_id: int) -> Location:
    location = db.session.get(Location, location_id)
    if location is None:
        raise LocationNotFoundError()
    return location


def _commit() -> None:
    try:
        db.session.commit()
    except IntegrityError as err:
        db.session.rollback()
        if "uq_location_fish_species" in str(err.orig):
            raise DuplicateFishError()
        raise  # neka druga greška baze – ne skrivamo je


def create_location(author: User, data: dict) -> Location:
    """Nova lokacija od podataka validiranih kroz LocationInputSchema."""
    changes = dict(data)
    fish = changes.pop("fish_species")
    location = Location(author=author, **changes)
    location.fish_species = fish
    db.session.add(location)
    _commit()
    return location


def _check_author(location: Location, user: User) -> None:
    # Pravo ima samo korisnik koji je objavio lokaciju (ne ni drugi autori).
    if location.author_id != user.id:
        raise NotLocationAuthorError()


def update_location(location_id: int, user: User, data: dict) -> Location:
    """Menja samo poslata polja (validirana kroz LocationUpdateSchema)."""
    location = get_location(location_id)
    _check_author(location, user)

    changes = dict(data)
    if "fish_species" in changes:
        location.fish_species = changes.pop("fish_species")
    for field, value in changes.items():
        setattr(location, field, value)
    _commit()
    return location


def delete_location(location_id: int, user: User) -> None:
    """Briše lokaciju; ribe (i kasnije ocene, omiljene, komentari) briše baza (CASCADE)."""
    location = get_location(location_id)
    _check_author(location, user)
    image = location.image
    db.session.delete(location)
    db.session.commit()
    # Slika se briše tek kada je brisanje iz baze uspelo.
    image_service.delete_image(image)


def set_location_image(location_id: int, user: User, file) -> Location:
    """Čuva novu sliku lokacije i briše prethodnu (InvalidImageError za loš fajl)."""
    location = get_location(location_id)
    _check_author(location, user)

    old_image = location.image
    new_image = image_service.save_image(file, "locations")
    location.image = new_image
    try:
        db.session.commit()
    except Exception:
        # Ako upis u bazu ne uspe, nova slika ne sme da ostane na disku.
        db.session.rollback()
        image_service.delete_image(new_image)
        raise

    image_service.delete_image(old_image)
    return location


def remove_location_image(location_id: int, user: User) -> Location:
    """Uklanja sliku lokacije (lokacija ostaje bez slike)."""
    location = get_location(location_id)
    _check_author(location, user)

    old_image = location.image
    location.image = None
    db.session.commit()
    image_service.delete_image(old_image)
    return location
