"""Rute za sopstveni profil: /api/users/me... (dogovor: docs/profil-api.md)."""
from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required
from marshmallow import ValidationError

from app.schemas.profile import PasswordChangeSchema, ProfileUpdateSchema
from app.schemas.user import UserSchema, first_errors
from app.security import get_current_user
from app.services import user_service
from app.services.auth_service import EmailTakenError
from app.services.image_service import InvalidImageError

bp = Blueprint("users", __name__, url_prefix="/api/users")

profile_schema = ProfileUpdateSchema()
password_schema = PasswordChangeSchema()
user_schema = UserSchema()


def _load(schema):
    """Vraća (podaci, None) ili (None, odgovor sa greškom)."""
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return None, (jsonify(error="Telo zahteva mora biti JSON objekat."), 400)
    try:
        return schema.load(body), None
    except ValidationError as err:
        return None, (
            jsonify(error="Neispravni podaci.", fields=first_errors(err.messages)),
            400,
        )


def _wrong_password(err):
    # 400, a ne 401: na 401 klijent briše token i odjavljuje korisnika.
    return jsonify(error=str(err), fields={"current_password": str(err)}), 400


@bp.patch("/me")
@jwt_required()
def update_me():
    data, error = _load(profile_schema)
    if error:
        return error
    if not set(data) - {"current_password"}:
        return jsonify(error="Nema podataka za izmenu."), 400

    try:
        user = user_service.update_profile(get_current_user(), data)
    except user_service.CurrentPasswordError as err:
        return _wrong_password(err)
    except EmailTakenError:
        return jsonify(
            error="Nalog sa ovom email adresom već postoji.",
            fields={"email": "Email je zauzet."},
        ), 409

    return jsonify(user=user_schema.dump(user)), 200


@bp.put("/me/password")
@jwt_required()
def change_password():
    data, error = _load(password_schema)
    if error:
        return error

    try:
        user_service.change_password(
            get_current_user(), data["current_password"], data["new_password"]
        )
    except user_service.CurrentPasswordError as err:
        return _wrong_password(err)

    return jsonify(message="Lozinka je promenjena."), 200


@bp.put("/me/image")
@jwt_required()
def upload_image():
    file = request.files.get("image")
    if file is None:
        return jsonify(error="Izaberite sliku (polje 'image')."), 400

    try:
        user = user_service.set_profile_image(get_current_user(), file)
    except InvalidImageError as err:
        return jsonify(error=str(err), fields={"image": str(err)}), 400

    return jsonify(user=user_schema.dump(user)), 200
