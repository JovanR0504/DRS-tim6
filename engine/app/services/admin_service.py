"""Admin: pregled i brisanje korisnika."""
from app.extensions import db
from app.models import Role, User
from app.services import image_service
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

    image = user.profile_image
    # Povezane redove (zahtevi za autora) briše baza preko ON DELETE CASCADE.
    db.session.delete(user)
    db.session.commit()
    # Slika se briše tek kada je brisanje iz baze uspelo.
    image_service.delete_image(image)
    notify_author_requests_changed()  # sa nalogom su obrisani i njegovi zahtevi
