"""Zaštita ruta: ko je prijavljen i koju ulogu ima (dogovor: docs/auth-api.md).

Upotreba u rutama:
    @jwt_required()                    – bilo koji prijavljen korisnik
    @role_required(Role.AUTHOR)        – samo autor (401 ako nije prijavljen, 403 ako nema ulogu)
    user = get_current_user()          – User iz baze za prijavljenog korisnika

Uloga se uvek čita iz baze, a ne iz tokena: kada admin promeni ulogu ili obriše
nalog, to važi odmah, bez nove prijave.
"""
from datetime import datetime, timezone
from functools import wraps

from flask import jsonify
from flask_jwt_extended import decode_token
from flask_jwt_extended import get_current_user as _jwt_current_user
from flask_jwt_extended import verify_jwt_in_request
from flask_jwt_extended.exceptions import JWTExtendedException
from jwt.exceptions import PyJWTError

from app.extensions import db, get_redis, jwt
from app.models import Role, User

# ------------------------------------------------------------ crna lista tokena
#
# Redis ključ jwt_blacklist:<jti> postoji dok odjavljeni token ne istekne sam.
# jti je jedinstveni ID svakog tokena (Flask-JWT-Extended ga sam dodaje).

def blacklist_key(jti: str) -> str:
    return f"jwt_blacklist:{jti}"


def revoke_token(jwt_payload: dict) -> None:
    """Stavlja token na crnu listu do trenutka kada bi ionako istekao."""
    expires_at = jwt_payload["exp"]
    seconds_left = int(expires_at - datetime.now(timezone.utc).timestamp())
    get_redis().set(blacklist_key(jwt_payload["jti"]), 1, ex=max(seconds_left, 1))


@jwt.token_in_blocklist_loader
def _is_token_revoked(jwt_header, jwt_payload) -> bool:
    return get_redis().exists(blacklist_key(jwt_payload["jti"])) == 1


# --------------------------------------------------------- prijavljeni korisnik

@jwt.user_lookup_loader
def _load_user(jwt_header, jwt_payload):
    """Za svaki zaštićen zahtev učitava korisnika iz baze (None ako je obrisan)."""
    return db.session.get(User, int(jwt_payload["sub"]))


def get_current_user() -> User:
    """Prijavljeni korisnik. Koristi se samo u rutama zaštićenim sa
    @jwt_required() ili @role_required(...)."""
    return _jwt_current_user()


def get_user_from_token(token) -> User | None:
    """Korisnik za dati token, ili None ako token ne važi.

    Za WebSocket: tamo nema Authorization zaglavlja, pa @jwt_required() ne može da se
    koristi. Proverava isto: potpis i rok, crnu listu i da li nalog još postoji.
    """
    if not isinstance(token, str):
        return None
    try:
        payload = decode_token(token)  # potpis i rok važenja
    except (PyJWTError, JWTExtendedException):
        return None
    if _is_token_revoked(None, payload):
        return None
    return _load_user(None, payload)


def role_required(*roles: Role):
    """Dozvoljava pristup samo korisnicima sa nekom od navedenih uloga.

    Primer: @role_required(Role.AUTHOR, Role.ADMIN)
    """

    def decorator(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            verify_jwt_in_request()  # 401 ako token nedostaje/ne važi
            if get_current_user().role not in roles:
                return jsonify(error="Nemate pravo pristupa."), 403
            return view(*args, **kwargs)

        return wrapper

    return decorator


# ------------------------------------------------- odgovori za neispravan token
# Sve greške sa tokenom vraćaju 401 i poruku na srpskom (format iz auth-api.md).

def _unauthorized(message: str):
    return jsonify(error=message), 401


@jwt.unauthorized_loader
def _missing_token(reason):
    return _unauthorized("Niste prijavljeni.")


@jwt.invalid_token_loader
def _invalid_token(reason):
    return _unauthorized("Neispravan token. Prijavite se ponovo.")


@jwt.expired_token_loader
def _expired_token(jwt_header, jwt_payload):
    return _unauthorized("Sesija je istekla. Prijavite se ponovo.")


@jwt.revoked_token_loader
def _revoked_token(jwt_header, jwt_payload):
    return _unauthorized("Odjavljeni ste. Prijavite se ponovo.")


@jwt.user_lookup_error_loader
def _user_not_found(jwt_header, jwt_payload):
    return _unauthorized("Nalog više ne postoji.")
