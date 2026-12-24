"""Admin: pregled i brisanje korisnika."""
from app.extensions import db
from app.models import Location, Role, User
from app.services import catch_service
from app.sockets import notify_author_requests_changed


class UserNotFoundError(Exception):
    """Korisnik sa tim ID-jem ne postoji."""


class AdminDeleteError(Exception):
    """Admin nalozi se ne brišu, da sistem ne ostane bez admina."""


def list_users(role: Role | None = None) -> list[User]:
    query = User.query
    if role is not None:
        query = query.filter_by(role=role)
    return query.order_by(User.id).all()


def delete_user(user_id: int) -> None:
    user = db.session.get(User, user_id)
    if user is None:
        raise UserNotFoundError()
    if user.role == Role.ADMIN:
        raise AdminDeleteError()

    # Slike se pamte pre brisanja, jer posle njega više ne znamo čije su bile:
    # profil korisnika, slike lokacija koje baza briše zajedno sa autorom, i slike
    # ulova (njegovih, i svih ulova na njegovim lokacijama).
    images = [user.profile_image]
    images += db.session.scalars(
        db.select(Location.image).where(Location.author_id == user.id, Location.image.is_not(None))
    ).all()
    images += catch_service.image_paths_for_user(user.id)

    # Povezane redove (zahtevi, lokacije, ocene, komentari...) briše baza preko ON DELETE CASCADE.
    db.session.delete(user)
    db.session.commit()
    # Slike se brišu tek kada je brisanje iz baze uspelo.
    catch_service.delete_images(images)
    notify_author_requests_changed()  # sa nalogom su obrisani i njegovi zahtevi
