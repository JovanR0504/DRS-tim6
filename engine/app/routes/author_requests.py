"""Rute za zahtev za ulogu autora (dogovor: docs/zahtevi-za-autora-api.md)."""
from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required
from marshmallow import ValidationError

from app.models import RequestStatus, Role
from app.schemas.author_request import (
    AdminAuthorRequestSchema,
    AuthorRequestSchema,
    RejectSchema,
)
from app.schemas.user import first_errors
from app.security import get_current_user, role_required
from app.services import author_request_service as service

bp = Blueprint("author_requests", __name__, url_prefix="/api/author-requests")
admin_bp = Blueprint(
    "admin_author_requests", __name__, url_prefix="/api/admin/author-requests"
)

request_schema = AuthorRequestSchema()
admin_request_schema = AdminAuthorRequestSchema()
reject_schema = RejectSchema()


# ---------------------------------------------------------------- korisnik

@bp.post("")
@role_required(Role.FISHERMAN)
def submit():
    try:
        author_request = service.submit(get_current_user())
    except service.PendingRequestExistsError:
        return jsonify(error="Već imate zahtev koji čeka odluku."), 409
    return jsonify(request=request_schema.dump(author_request)), 201


@bp.get("/me")
@jwt_required()
def my_request():
    """Poslednji zahtev prijavljenog korisnika, ili null ako ga nikad nije slao."""
    latest = service.latest_for(get_current_user())
    return jsonify(request=request_schema.dump(latest) if latest else None), 200


# ------------------------------------------------------------------- admin

@admin_bp.get("")
@role_required(Role.ADMIN)
def list_requests():
    try:
        status = RequestStatus(request.args.get("status", "pending"))
    except ValueError:
        return jsonify(error="Status mora biti: pending, approved ili rejected."), 400
    items = service.list_by_status(status)
    return jsonify(requests=admin_request_schema.dump(items, many=True)), 200


def _decide(action):
    """Izvršava odluku i pretvara greške servisa u HTTP odgovore."""
    try:
        author_request = action()
    except service.RequestNotFoundError:
        return jsonify(error="Zahtev ne postoji."), 404
    except service.AlreadyDecidedError:
        return jsonify(error="O ovom zahtevu je već odlučeno."), 409
    return jsonify(request=admin_request_schema.dump(author_request)), 200


@admin_bp.post("/<int:request_id>/approve")
@role_required(Role.ADMIN)
def approve(request_id):
    return _decide(lambda: service.approve(request_id))


@admin_bp.post("/<int:request_id>/reject")
@role_required(Role.ADMIN)
def reject(request_id):
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return jsonify(error="Telo zahteva mora biti JSON objekat."), 400
    try:
        data = reject_schema.load(body)
    except ValidationError as err:
        return jsonify(error="Neispravni podaci.", fields=first_errors(err.messages)), 400
    return _decide(lambda: service.reject(request_id, data["reason"]))
