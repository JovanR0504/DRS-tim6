"""Rute za ocene lokacija: /api/locations/<id>/rating (dogovor: docs/lokacije-api.md)."""
from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required
from marshmallow import ValidationError

from app.schemas.location import RatingSchema, rating_summary
from app.schemas.user import first_errors
from app.security import get_current_user
from app.services import rating_service as service
from app.services.location_service import LocationNotFoundError

bp = Blueprint("location_ratings", __name__, url_prefix="/api/locations")

rating_schema = RatingSchema()


def _summary(location, my_value):
    """Odgovor posle promene: moja ocena + novi prosek i broj ocena lokacije."""
    return jsonify(rating=my_value, **rating_summary(location)), 200


def _not_found():
    return jsonify(error="Lokacija ne postoji."), 404


@bp.get("/<int:location_id>/rating")
@jwt_required()
def get_my_rating(location_id):
    try:
        value = service.my_rating(location_id, get_current_user())
    except LocationNotFoundError:
        return _not_found()
    return jsonify(rating=value), 200


# Oceniti sme svaki prijavljen korisnik osim autora te lokacije.

@bp.put("/<int:location_id>/rating")
@jwt_required()
def rate(location_id):
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return jsonify(error="Telo zahteva mora biti JSON objekat."), 400
    try:
        data = rating_schema.load(body)
    except ValidationError as err:
        return jsonify(error="Neispravni podaci.", fields=first_errors(err.messages)), 400

    try:
        location = service.rate(location_id, get_current_user(), data["value"])
    except LocationNotFoundError:
        return _not_found()
    except service.OwnLocationRatingError:
        return jsonify(error="Ne možete oceniti sopstvenu lokaciju."), 403
    return _summary(location, data["value"])


@bp.delete("/<int:location_id>/rating")
@jwt_required()
def remove_rating(location_id):
    try:
        location = service.remove_rating(location_id, get_current_user())
    except LocationNotFoundError:
        return _not_found()
    except service.RatingNotFoundError:
        return jsonify(error="Niste ocenili ovu lokaciju."), 404
    return _summary(location, None)
