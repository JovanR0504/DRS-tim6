"""Rute za autentifikaciju: /api/auth/... (dogovor: docs/auth-api.md)."""
from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt, jwt_required
from marshmallow import ValidationError

from app.schemas.user import LoginSchema, RegisterSchema, UserSchema, first_errors
from app.security import get_current_user, revoke_token
from app.services import auth_service

bp = Blueprint("auth", __name__, url_prefix="/api/auth")

register_schema = RegisterSchema()
login_schema = LoginSchema()
user_schema = UserSchema()


def _json_body():
    """Telo zahteva kao dict, ili None ako nije ispravan JSON objekat."""
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else None


def _bad_json():
    return jsonify(error="Telo zahteva mora biti JSON objekat."), 400


def _invalid(err: ValidationError):
    return jsonify(error="Neispravni podaci.", fields=first_errors(err.messages)), 400


@bp.post("/register")
def register():
    data = _json_body()
    if data is None:
        return _bad_json()

    try:
        valid = register_schema.load(data)
    except ValidationError as err:
        return _invalid(err)

    try:
        user = auth_service.register_user(valid)
    except auth_service.EmailTakenError:
        return jsonify(
            error="Nalog sa ovom email adresom već postoji.",
            fields={"email": "Email je zauzet."},
        ), 409

    return jsonify(user=user_schema.dump(user)), 201


@bp.post("/login")
def login():
    data = _json_body()
    if data is None:
        return _bad_json()

    try:
        valid = login_schema.load(data)
    except ValidationError as err:
        return _invalid(err)

    try:
        token, user = auth_service.login_user(valid["email"], valid["password"])
    except auth_service.InvalidCredentialsError:
        return jsonify(error="Pogrešan email ili lozinka."), 401
    except auth_service.LoginBlockedError as err:
        return jsonify(
            error=(
                "Previše neuspešnih pokušaja prijave. "
                f"Pokušaj ponovo za {err.minutes_left} min."
            )
        ), 429

    return jsonify(access_token=token, user=user_schema.dump(user)), 200


@bp.post("/logout")
@jwt_required()
def logout():
    # Token ostaje na crnoj listi u Redis-u dok ne istekne; posle toga ga Redis sam briše.
    revoke_token(get_jwt())
    return jsonify(message="Uspešno ste se odjavili."), 200


@bp.get("/me")
@jwt_required()
def me():
    return jsonify(user=user_schema.dump(get_current_user())), 200
