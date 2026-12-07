"""Poslovna logika autentifikacije: registracija i prijava."""
import math

from flask import current_app
from flask_jwt_extended import create_access_token
from sqlalchemy.exc import IntegrityError

from app.extensions import db, get_redis
from app.models import Role, User


class EmailTakenError(Exception):
    """Korisnik sa tim emailom već postoji."""


class InvalidCredentialsError(Exception):
    """Pogrešan email ili lozinka."""


class LoginBlockedError(Exception):
    """Previše neuspešnih prijava; nalog je privremeno blokiran."""

    def __init__(self, minutes_left: int):
        super().__init__(minutes_left)
        self.minutes_left = minutes_left


def _normalize_email(email: str) -> str:
    return (email or "").strip().lower()


# ---------------------------------------------------------------- registracija

def register_user(data: dict) -> User:
    """Pravi novog korisnika iz već validiranih podataka (RegisterSchema).

    Nov korisnik je uvek ribolovac; ulogu autora dodeljuje admin.
    """
    email = _normalize_email(data["email"])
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


# ---------------------------------------------------------------------- prijava
#
# Redis ključevi (oba ističu sama, TTL):
#   login_fail:<email>  – broj neuspešnih pokušaja u poslednjih LOGIN_BLOCK_MINUTES minuta
#   login_block:<email> – postoji dok je nalog blokiran
# Prati se email koji je unet, bez obzira da li nalog postoji (pogrešan email
# ili lozinka se tretiraju isto, da napadač ne sazna koji emailovi postoje).

def _fail_key(email: str) -> str:
    return f"login_fail:{email}"


def _block_key(email: str) -> str:
    return f"login_block:{email}"


def _block_seconds() -> int:
    return current_app.config["LOGIN_BLOCK_MINUTES"] * 60


def _record_failure(email: str) -> None:
    """Broji promašaj; kada se dostigne limit, blokira nalog i baca LoginBlockedError."""
    redis = get_redis()
    attempts = redis.incr(_fail_key(email))
    if attempts == 1:
        # Prozor brojanja počinje od prvog promašaja.
        redis.expire(_fail_key(email), _block_seconds())

    if attempts >= current_app.config["LOGIN_MAX_ATTEMPTS"]:
        redis.set(_block_key(email), 1, ex=_block_seconds())
        redis.delete(_fail_key(email))
        raise LoginBlockedError(current_app.config["LOGIN_BLOCK_MINUTES"])


def login_user(email: str, password: str) -> tuple[str, User]:
    """Proverava kredencijale i vraća (JWT access token, korisnik)."""
    email = _normalize_email(email)
    redis = get_redis()

    # Dok je blokada aktivna, ne proverava se ni ispravna lozinka.
    seconds_left = redis.ttl(_block_key(email))
    if seconds_left > 0:
        raise LoginBlockedError(math.ceil(seconds_left / 60))

    user = User.query.filter_by(email=email).first()
    if user is None or not user.check_password(password):
        _record_failure(email)
        raise InvalidCredentialsError()

    redis.delete(_fail_key(email))  # uspešna prijava briše raniji brojač
    token = create_access_token(
        identity=str(user.id),  # JWT "sub" mora biti tekst
        additional_claims={"role": user.role.value},
    )
    return token, user
