"""Poslovna logika profila: izmena podataka, lozinke i slike."""
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models import User
from app.services import image_service
from app.services.auth_service import EmailTakenError


class CurrentPasswordError(Exception):
    """Trenutna lozinka nedostaje ili nije tačna; poruka je za korisnika."""


def _verify_current_password(user: User, password: str | None) -> None:
    if not password:
        raise CurrentPasswordError("Unesite trenutnu lozinku.")
    if not user.check_password(password):
        raise CurrentPasswordError("Trenutna lozinka nije tačna.")


def update_profile(user: User, data: dict) -> User:
    """Menja poslata polja (već validirana kroz ProfileUpdateSchema)."""
    changes = dict(data)
    current_password = changes.pop("current_password", None)

    if "email" in changes:
        changes["email"] = changes["email"].strip().lower()
        # Isti email (npr. forma šalje sva polja) nije promena i ne traži lozinku.
        if changes["email"] != user.email:
            # Prvo lozinka, da se bez nje ne može proveravati koji emailovi postoje.
            _verify_current_password(user, current_password)
            if User.query.filter_by(email=changes["email"]).first():
                raise EmailTakenError()

    for field, value in changes.items():
        setattr(user, field, value)

    try:
        db.session.commit()
    except IntegrityError:
        # Neko je u međuvremenu zauzeo isti email: hvata ga unique u bazi.
        db.session.rollback()
        raise EmailTakenError()
    return user


def change_password(user: User, current_password: str, new_password: str) -> None:
    _verify_current_password(user, current_password)
    user.set_password(new_password)
    db.session.commit()


def set_profile_image(user: User, file) -> User:
    """Čuva novu sliku profila i briše prethodnu."""
    old_image = user.profile_image
    new_image = image_service.save_image(file, "profiles")

    user.profile_image = new_image
    try:
        db.session.commit()
    except Exception:
        # Ako upis u bazu ne uspe, nova slika ne sme da ostane na disku.
        db.session.rollback()
        image_service.delete_image(new_image)
        raise

    image_service.delete_image(old_image)
    return user
