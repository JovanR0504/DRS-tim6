"""Rute za omiljene lokacije (dogovor: docs/lokacije-api.md)."""
from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required

from app.schemas.location import LocationSchema
from app.security import get_current_user
from app.services import favorite_service as service
from app.services.location_service import LocationNotFoundError

bp = Blueprint("location_favorites", __name__, url_prefix="/api/locations")

location_schema = LocationSchema()


def _state(location, favorite: bool):
    """Odgovor posle promene: da li je omiljena + novi broj omiljenih."""
    return jsonify(favorite=favorite, favorite_count=location.favorite_count or 0), 200


def _not_found():
    return jsonify(error="Lokacija ne postoji."), 404


@bp.get("/favorites")
@jwt_required()
def my_favorites():
    locations = service.my_favorites(get_current_user())
    return jsonify(locations=location_schema.dump(locations, many=True)), 200


@bp.get("/<int:location_id>/favorite")
@jwt_required()
def is_favorite(location_id):
    try:
        favorite = service.is_favorite(location_id, get_current_user())
    except LocationNotFoundError:
        return _not_found()
    return jsonify(favorite=favorite), 200


# PUT i DELETE se smeju ponoviti bez greške, pa klijent može dugme samo da "prebacuje".

@bp.put("/<int:location_id>/favorite")
@jwt_required()
def add_favorite(location_id):
    try:
        location = service.add_favorite(location_id, get_current_user())
    except LocationNotFoundError:
        return _not_found()
    except service.OwnLocationFavoriteError:
        return jsonify(error="Ne možete dodati sopstvenu lokaciju u omiljene."), 403
    return _state(location, True)


@bp.delete("/<int:location_id>/favorite")
@jwt_required()
def remove_favorite(location_id):
    try:
        location = service.remove_favorite(location_id, get_current_user())
    except LocationNotFoundError:
        return _not_found()
    return _state(location, False)
