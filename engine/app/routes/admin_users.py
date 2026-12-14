"""Admin rute za korisnike: /api/admin/users (dogovor: docs/admin-api.md)."""
from flask import Blueprint, jsonify, request

from app.models import Role
from app.schemas.user import UserSchema
from app.security import role_required
from app.services import admin_service

bp = Blueprint("admin_users", __name__, url_prefix="/api/admin/users")

users_schema = UserSchema(many=True)


@bp.get("")
@role_required(Role.ADMIN)
def list_users():
    role = request.args.get("role")
    if role is not None:
        try:
            role = Role(role)
        except ValueError:
            return jsonify(error="Uloga mora biti: fisherman, author ili admin."), 400
    return jsonify(users=users_schema.dump(admin_service.list_users(role))), 200


@bp.delete("/<int:user_id>")
@role_required(Role.ADMIN)
def delete_user(user_id):
    try:
        admin_service.delete_user(user_id)
    except admin_service.UserNotFoundError:
        return jsonify(error="Korisnik ne postoji."), 404
    except admin_service.AdminDeleteError:
        return jsonify(error="Admin nalog se ne može obrisati."), 403
    return jsonify(message="Nalog je obrisan."), 200
