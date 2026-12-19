"""Rute za komentare na lokacije (dogovor: docs/lokacije-api.md)."""
from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required
from marshmallow import ValidationError

from app.schemas.comment import CommentInputSchema, CommentSchema, CommentUpdateSchema
from app.schemas.user import first_errors
from app.security import get_current_user
from app.services import comment_service as service
from app.services.location_service import LocationNotFoundError

# Bez zajedničkog prefiksa: lista i dodavanje idu uz lokaciju, a izmena i brisanje
# preko ID-ja komentara.
bp = Blueprint("location_comments", __name__)

input_schema = CommentInputSchema()
update_schema = CommentUpdateSchema()
comment_schema = CommentSchema()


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


def _location_not_found():
    return jsonify(error="Lokacija ne postoji."), 404


def _comment_errors(action):
    """Izvršava akciju nad komentarom i pretvara greške servisa u HTTP odgovore."""
    try:
        return action()
    except service.CommentNotFoundError:
        return jsonify(error="Komentar ne postoji."), 404
    except service.NotCommentOwnerError:
        return jsonify(error="Možete menjati i brisati samo svoje komentare."), 403


@bp.get("/api/locations/<int:location_id>/comments")
def list_comments(location_id):
    """Javno, kao i sama lokacija."""
    try:
        comments = service.list_comments(location_id)
    except LocationNotFoundError:
        return _location_not_found()
    return jsonify(comments=comment_schema.dump(comments, many=True)), 200


@bp.post("/api/locations/<int:location_id>/comments")
@jwt_required()
def create_comment(location_id):
    data, error = _load(input_schema)
    if error:
        return error
    try:
        comment = service.create_comment(location_id, get_current_user(), data)
    except LocationNotFoundError:
        return _location_not_found()
    return jsonify(comment=comment_schema.dump(comment)), 201


@bp.patch("/api/comments/<int:comment_id>")
@jwt_required()
def update_comment(comment_id):
    data, error = _load(update_schema)
    if error:
        return error
    if not data:
        return jsonify(error="Nema podataka za izmenu."), 400

    def action():
        comment = service.update_comment(comment_id, get_current_user(), data)
        return jsonify(comment=comment_schema.dump(comment)), 200

    return _comment_errors(action)


@bp.delete("/api/comments/<int:comment_id>")
@jwt_required()
def delete_comment(comment_id):
    def action():
        service.delete_comment(comment_id, get_current_user())
        return jsonify(message="Komentar je obrisan."), 200

    return _comment_errors(action)
