"""Rute za ribolovne lokacije (dogovor: docs/lokacije-api.md)."""
from flask import Blueprint, jsonify, request
from marshmallow import ValidationError

from app.models import Difficulty, Role, WaterType
from app.schemas.location import LocationInputSchema, LocationSchema, LocationUpdateSchema
from app.schemas.user import first_errors
from app.security import get_current_user, role_required
from app.services import location_service as service
from app.services.image_service import InvalidImageError

bp = Blueprint("locations", __name__, url_prefix="/api/locations")

input_schema = LocationInputSchema()
update_schema = LocationUpdateSchema()
location_schema = LocationSchema()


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


def _service_error(err):
    """Greške servisa → HTTP odgovor."""
    if isinstance(err, service.LocationNotFoundError):
        return jsonify(error="Lokacija ne postoji."), 404
    if isinstance(err, service.NotLocationAuthorError):
        return jsonify(error="Samo autor lokacije može da je menja ili briše."), 403
    message = "Ista riba je navedena više puta."
    return jsonify(error=message, fields={"fish_species": message}), 400


SERVICE_ERRORS = (
    service.LocationNotFoundError,
    service.NotLocationAuthorError,
    service.DuplicateFishError,
)


def _parse_filters():
    """Filteri iz query stringa: ?q=&water_type=&difficulty=&author_id=&fish="""
    args = request.args
    filters = {"q": args.get("q", "").strip(), "fish": args.get("fish", "").strip()}
    try:
        if args.get("water_type"):
            filters["water_type"] = WaterType(args["water_type"])
        if args.get("difficulty"):
            filters["difficulty"] = Difficulty(args["difficulty"])
    except ValueError:
        return None, (jsonify(error="Neispravan tip vode ili težina u filteru."), 400)
    if args.get("author_id"):
        # isdecimal, ne isdigit: isdigit prihvata i "²", na kome int() puca (500)
        if not args["author_id"].isdecimal():
            return None, (jsonify(error="author_id mora biti ceo broj."), 400)
        filters["author_id"] = int(args["author_id"])
    return filters, None


# Pregled je javan: lokacije može da vidi i neprijavljen posetilac.

@bp.get("")
def list_locations():
    filters, error = _parse_filters()
    if error:
        return error
    locations = service.list_locations(filters)
    return jsonify(locations=location_schema.dump(locations, many=True)), 200


@bp.get("/<int:location_id>")
def get_location(location_id):
    try:
        location = service.get_location(location_id)
    except SERVICE_ERRORS as err:
        return _service_error(err)
    return jsonify(location=location_schema.dump(location)), 200


# Dodavanje, izmena i brisanje: samo autor (a menja/briše samo svoje lokacije).

@bp.post("")
@role_required(Role.AUTHOR)
def create_location():
    data, error = _load(input_schema)
    if error:
        return error
    try:
        location = service.create_location(get_current_user(), data)
    except SERVICE_ERRORS as err:
        return _service_error(err)
    return jsonify(location=location_schema.dump(location)), 201


@bp.patch("/<int:location_id>")
@role_required(Role.AUTHOR)
def update_location(location_id):
    data, error = _load(update_schema)
    if error:
        return error
    if not data:
        return jsonify(error="Nema podataka za izmenu."), 400
    try:
        location = service.update_location(location_id, get_current_user(), data)
    except SERVICE_ERRORS as err:
        return _service_error(err)
    return jsonify(location=location_schema.dump(location)), 200


@bp.delete("/<int:location_id>")
@role_required(Role.AUTHOR)
def delete_location(location_id):
    try:
        service.delete_location(location_id, get_current_user())
    except SERVICE_ERRORS as err:
        return _service_error(err)
    return jsonify(message="Lokacija je obrisana."), 200


# Slika lokacije: multipart/form-data, polje "image" (kao slika profila).

@bp.put("/<int:location_id>/image")
@role_required(Role.AUTHOR)
def upload_image(location_id):
    file = request.files.get("image")
    if file is None:
        return jsonify(error="Izaberite sliku (polje 'image')."), 400
    try:
        location = service.set_location_image(location_id, get_current_user(), file)
    except SERVICE_ERRORS as err:
        return _service_error(err)
    except InvalidImageError as err:
        return jsonify(error=str(err), fields={"image": str(err)}), 400
    return jsonify(location=location_schema.dump(location)), 200


@bp.delete("/<int:location_id>/image")
@role_required(Role.AUTHOR)
def delete_image(location_id):
    try:
        location = service.remove_location_image(location_id, get_current_user())
    except SERVICE_ERRORS as err:
        return _service_error(err)
    return jsonify(location=location_schema.dump(location)), 200
