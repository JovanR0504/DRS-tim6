"""Testovi za @role_required i get_current_user (app/security.py).

Pravi se posebna aplikacija sa probnim rutama, jer prave rute za autore i
admine prave drugi članovi tima.
"""
import pytest
from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required

from app import create_app
from app.config import TestConfig
from app.extensions import db
from app.models import Role
from app.security import get_current_user, role_required

probe = Blueprint("probe", __name__, url_prefix="/api/probe")


@probe.get("/author")
@role_required(Role.AUTHOR)
def author_only():
    return jsonify(user_id=get_current_user().id)


@probe.get("/admin")
@role_required(Role.ADMIN)
def admin_only():
    return jsonify(ok=True)


@probe.get("/author-or-admin")
@role_required(Role.AUTHOR, Role.ADMIN)
def author_or_admin():
    return jsonify(ok=True)


@probe.get("/anyone")
@jwt_required()
def anyone_logged_in():
    return jsonify(role=get_current_user().role.value)


@pytest.fixture
def probe_client(db_app):
    app = create_app(TestConfig)
    app.register_blueprint(probe)
    with app.app_context():
        yield app.test_client()


@pytest.mark.parametrize(
    "path, role, expected",
    [
        ("/api/probe/author", Role.FISHERMAN, 403),
        ("/api/probe/author", Role.AUTHOR, 200),
        ("/api/probe/author", Role.ADMIN, 403),
        ("/api/probe/admin", Role.FISHERMAN, 403),
        ("/api/probe/admin", Role.AUTHOR, 403),
        ("/api/probe/admin", Role.ADMIN, 200),
        ("/api/probe/author-or-admin", Role.FISHERMAN, 403),
        ("/api/probe/author-or-admin", Role.AUTHOR, 200),
        ("/api/probe/author-or-admin", Role.ADMIN, 200),
        ("/api/probe/anyone", Role.FISHERMAN, 200),
    ],
)
def test_access_by_role(probe_client, make_user, auth_header, path, role, expected):
    user = make_user(role=role)

    response = probe_client.get(path, headers=auth_header(user))

    assert response.status_code == expected
    if expected == 403:
        assert response.get_json() == {"error": "Nemate pravo pristupa."}


def test_role_required_without_token_returns_401(probe_client):
    response = probe_client.get("/api/probe/author")

    assert response.status_code == 401
    assert response.get_json() == {"error": "Niste prijavljeni."}


def test_get_current_user_returns_user_from_token(probe_client, make_user, auth_header):
    author = make_user(role=Role.AUTHOR)

    response = probe_client.get("/api/probe/author", headers=auth_header(author))

    assert response.get_json() == {"user_id": author.id}


def test_role_change_applies_without_new_login(probe_client, make_user, auth_header):
    # Token je napravljen dok je korisnik bio ribolovac (uloga u tokenu: fisherman).
    user = make_user(role=Role.FISHERMAN)
    headers = auth_header(user)
    assert probe_client.get("/api/probe/author", headers=headers).status_code == 403

    # Admin mu dodeli ulogu autora; isti stari token sada prolazi.
    user.role = Role.AUTHOR
    db.session.commit()

    assert probe_client.get("/api/probe/author", headers=headers).status_code == 200
