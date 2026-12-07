"""Poslovna logika autentifikacije: registracija i prijava."""
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models import Role, User


class EmailTakenError(Exception):
    """Korisnik sa tim emailom već postoji."""


def register_user(data: dict) -> User:
    """Pravi novog korisnika iz već validiranih podataka (RegisterSchema).

    Nov korisnik je uvek ribolovac; ulogu autora dodeljuje admin.
    """
    email = data["email"].strip().lower()
    if User.query.filter_by(email=email).first():
        raise EmailTakenError()

    user = User(
        first_name=data["first_name"],
        last_name=data["last_name"],
        email=email,
        date_of_birth=data["date_of_birth"],
        gender=data["gender"],
        country=data["country"],
        street=data["street"],
        street_number=data["street_number"],
        role=Role.FISHERMAN,
    )
    user.set_password(data["password"])
    db.session.add(user)
    try:
        db.session.commit()
    except IntegrityError:
        # Dva istovremena zahteva sa istim emailom: baza (unique) hvata drugi.
        db.session.rollback()
        raise EmailTakenError()
    return user
