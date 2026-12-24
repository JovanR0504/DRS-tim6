"""Rute dnevnika ulova (dogovor: docs/dnevnik-ulova-api.md)."""
from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required
from marshmallow import ValidationError

from app.schemas.catch import CatchInputSchema, CatchSchema, CatchUpdateSchema
from app.schemas.user import first_errors
from app.security import get_current_user
from app.services import catch_service as service
from app.services.image_service import InvalidImageError
from app.services.location_service import LocationNotFoundError

# Bez zajedničkog prefiksa: ulovi lokacije idu uz lokaciju, ostalo preko /api/catches.
bp = Blueprint("catches", __name__)

input_schema = CatchInputSchema()
update_schema = CatchUpdateSchema()
catch_schema = CatchSchema()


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


def _catch_errors(action):
    """Izvršava akciju nad ulovom i pretvara greške servisa u HTTP odgovore."""
    try:
        return action()
    except service.CatchNotFoundError:
        return jsonify(error="Ulov ne postoji."), 404
    except service.NotCatchOwnerError:
        return jsonify(error="Možete menjati i brisati samo svoje ulove."), 403
    except InvalidImageError as err:
        return jsonify(error=str(err), fields={"image": str(err)}), 400


@bp.post("/api/catches")
@jwt_required()
def create_catch():
    data, error = _load(input_schema)
    if error:
        return error
    try:
        catch = service.create_catch(get_current_user(), data)
    except LocationNotFoundError:
        message = "Lokacija ne postoji."
        return jsonify(error=message, fields={"location_id": message}), 400
    return jsonify(catch=catch_schema.dump(catch)), 201


@bp.get("/api/catches/me")
@jwt_required()
def my_catches():
    catches = service.list_my_catches(get_current_user())
    return jsonify(catches=catch_schema.dump(catches, many=True)), 200


@bp.patch("/api/catches/<int:catch_id>")
@jwt_required()
def update_catch(catch_id):
    data, error = _load(update_schema)
    if error:
        return error
    if not data:
        return jsonify(error="Nema podataka za izmenu."), 400

    def action():
        catch = service.update_catch(catch_id, get_current_user(), data)
        return jsonify(catch=catch_schema.dump(catch)), 200

    return _catch_errors(action)


@bp.delete("/api/catches/<int:catch_id>")
@jwt_required()
def delete_catch(catch_id):
    def action():
        service.delete_catch(catch_id, get_current_user())
        return jsonify(message="Ulov je obrisan."), 200

    return _catch_errors(action)


# Slika ulova: multipart/form-data, polje "image" (kao slika profila).

@bp.put("/api/catches/<int:catch_id>/image")
@jwt_required()
def upload_image(catch_id):
    file = request.files.get("image")
    if file is None:
        return jsonify(error="Izaberite sliku (polje 'image')."), 400

    def action():
        catch = service.set_catch_image(catch_id, get_current_user(), file)
        return jsonify(catch=catch_schema.dump(catch)), 200

    return _catch_errors(action)


@bp.delete("/api/catches/<int:catch_id>/image")
@jwt_required()
def delete_image(catch_id):
    def action():
        catch = service.remove_catch_image(catch_id, get_current_user())
        return jsonify(catch=catch_schema.dump(catch)), 200

    return _catch_errors(action)


@bp.get("/api/locations/<int:location_id>/catches")
def location_catches(location_id):
    """Javno, kao i sama lokacija: lista ulova i rekordni ulov."""
    try:
        catches, record = service.list_location_catches(location_id)
    except LocationNotFoundError:
        return jsonify(error="Lokacija ne postoji."), 404
    return jsonify(
        catches=catch_schema.dump(catches, many=True),
        record=catch_schema.dump(record) if record else None,
    ), 200
