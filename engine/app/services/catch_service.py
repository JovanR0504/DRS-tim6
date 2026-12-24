"""Poslovna logika dnevnika ulova: beleženje, izmena, brisanje, slike i rekord."""
from app.extensions import db
from app.models import Catch, Location, User
from app.services import image_service
from app.services.location_service import get_location


class CatchNotFoundError(Exception):
    """Ulov sa tim ID-jem ne postoji."""


class NotCatchOwnerError(Exception):
    """Korisnik menja ili briše tuđ ulov."""


def create_catch(user: User, data: dict) -> Catch:
    """Ulov na postojećoj lokaciji (LocationNotFoundError ako lokacije nema)."""
    changes = dict(data)
    location = get_location(changes.pop("location_id"))
    catch = Catch(user=user, location=location, **changes)
    db.session.add(catch)
    db.session.commit()
    return catch


def list_my_catches(user: User) -> list[Catch]:
    """Ulovi prijavljenog korisnika, najnoviji (po datumu ulova) prvi."""
    return (
        Catch.query.filter_by(user_id=user.id)
        .order_by(Catch.caught_on.desc(), Catch.id.desc())
        .all()
    )


def list_location_catches(location_id: int) -> tuple[list[Catch], Catch | None]:
    """Ulovi na lokaciji (najnoviji prvi) i rekordni ulov, ili None ako ulova nema.

    Rekord je najteža riba; kod iste težine važi raniji upis (manji ID).
    """
    get_location(location_id)
    catches = (
        Catch.query.filter_by(location_id=location_id)
        .order_by(Catch.caught_on.desc(), Catch.id.desc())
        .all()
    )
    record = min(catches, key=lambda c: (-c.weight_kg, c.id), default=None)
    return catches, record


def _get_own_catch(catch_id: int, user: User) -> Catch:
    catch = db.session.get(Catch, catch_id)
    if catch is None:
        raise CatchNotFoundError()
    if catch.user_id != user.id:
        raise NotCatchOwnerError()
    return catch


def update_catch(catch_id: int, user: User, data: dict) -> Catch:
    catch = _get_own_catch(catch_id, user)
    for field, value in data.items():
        setattr(catch, field, value)
    db.session.commit()
    return catch


def delete_catch(catch_id: int, user: User) -> None:
    catch = _get_own_catch(catch_id, user)
    image = catch.image
    db.session.delete(catch)
    db.session.commit()
    # Slika se briše tek kada je brisanje iz baze uspelo.
    image_service.delete_image(image)


def set_catch_image(catch_id: int, user: User, file) -> Catch:
    """Čuva novu sliku ulova i briše prethodnu (InvalidImageError za loš fajl)."""
    catch = _get_own_catch(catch_id, user)

    old_image = catch.image
    new_image = image_service.save_image(file, "catches")
    catch.image = new_image
    try:
        db.session.commit()
    except Exception:
        # Ako upis u bazu ne uspe, nova slika ne sme da ostane na disku.
        db.session.rollback()
        image_service.delete_image(new_image)
        raise

    image_service.delete_image(old_image)
    return catch


def remove_catch_image(catch_id: int, user: User) -> Catch:
    """Uklanja sliku ulova (ulov ostaje bez slike)."""
    catch = _get_own_catch(catch_id, user)
    old_image = catch.image
    catch.image = None
    db.session.commit()
    image_service.delete_image(old_image)
    return catch


# ---------------------------------------------------------------- brisanje slika
# Kada se obriše korisnik ili lokacija, ulove briše baza (CASCADE), a slike sa
# diska moraju da se obrišu ručno. Putanje se pamte PRE brisanja, a slike brišu
# posle commit-a:
#     images = catch_service.image_paths_for_location(location.id)
#     ...delete + commit...
#     catch_service.delete_images(images)

def image_paths_for_user(user_id: int) -> list[str]:
    """Slike svih ulova koje je korisnik upisao i svih ulova na njegovim lokacijama."""
    own = db.select(Catch.image).where(Catch.user_id == user_id)
    on_his_locations = (
        db.select(Catch.image)
        .join(Location, Location.id == Catch.location_id)
        .where(Location.author_id == user_id)
    )
    rows = db.session.scalars(own.union(on_his_locations)).all()
    return [path for path in rows if path]


def image_paths_for_location(location_id: int) -> list[str]:
    """Slike svih ulova na lokaciji."""
    rows = db.session.scalars(
        db.select(Catch.image).where(Catch.location_id == location_id, Catch.image.is_not(None))
    ).all()
    return list(rows)


def delete_images(paths: list[str]) -> None:
    for path in paths:
        image_service.delete_image(path)
