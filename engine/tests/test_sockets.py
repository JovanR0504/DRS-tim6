"""Testovi za WebSocket: ko sme da se poveže i ko dobija obaveštenja o zahtevima."""
from datetime import timedelta

import pytest
from flask_jwt_extended import create_access_token

from app.extensions import db, socketio
from app.models import Role
from app.sockets import AUTHOR_REQUESTS_CHANGED

SUBMIT = "/api/author-requests"
ADMIN = "/api/admin/author-requests"


def token_for(user, **kwargs):
    return create_access_token(identity=str(user.id), **kwargs)


@pytest.fixture
def connect(db_app):
    """connect({"token": ...}) -> Socket.IO test klijent; na kraju testa prekida veze."""
    clients = []

    def _connect(auth=None):
        client = socketio.test_client(db_app, auth=auth)
        clients.append(client)
        return client

    yield _connect
    for client in clients:
        if client.is_connected():
            client.disconnect()


def events(client):
    """Imena događaja pristiglih od poslednjeg poziva."""
    return [event["name"] for event in client.get_received()]


# ------------------------------------------------------------- povezivanje

@pytest.mark.parametrize("auth", [None, {}, {"token": None}, {"token": 5}, {"token": "nije-token"}, "x"])
def test_connection_without_valid_token_is_refused(connect, auth):
    assert not connect(auth).is_connected()


def test_expired_token_is_refused(connect, make_user):
    token = token_for(make_user(role=Role.ADMIN), expires_delta=timedelta(seconds=-1))

    assert not connect({"token": token}).is_connected()


def test_token_is_refused_after_logout(db_client, connect, make_user):
    token = token_for(make_user(role=Role.ADMIN))
    assert connect({"token": token}).is_connected()

    response = db_client.post("/api/auth/logout", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 200
    assert not connect({"token": token}).is_connected()


def test_token_of_deleted_user_is_refused(connect, make_user):
    user = make_user()
    token = token_for(user)
    db.session.delete(user)
    db.session.commit()

    assert not connect({"token": token}).is_connected()


# ------------------------------------------------------------- obaveštenja

def test_every_admin_is_notified_about_new_request(db_client, connect, make_user, auth_header):
    admins = [connect({"token": token_for(make_user(role=Role.ADMIN))}) for _ in range(2)]

    response = db_client.post(SUBMIT, headers=auth_header(make_user()))

    assert response.status_code == 201
    assert [events(admin) for admin in admins] == [[AUTHOR_REQUESTS_CHANGED]] * 2


@pytest.mark.parametrize("role", [Role.FISHERMAN, Role.AUTHOR])
def test_other_roles_are_not_notified(db_client, connect, make_user, auth_header, role):
    other = connect({"token": token_for(make_user(role=role))})
    assert other.is_connected()

    db_client.post(SUBMIT, headers=auth_header(make_user()))

    assert events(other) == []


def test_rejected_submit_does_not_notify(db_client, connect, make_user, auth_header):
    headers = auth_header(make_user())
    db_client.post(SUBMIT, headers=headers)
    admin = connect({"token": token_for(make_user(role=Role.ADMIN))})

    assert db_client.post(SUBMIT, headers=headers).status_code == 409  # već čeka odluku
    assert events(admin) == []


@pytest.mark.parametrize("action, body", [("approve", None), ("reject", {"reason": "Razlog"})])
def test_admins_are_notified_about_decision(db_client, connect, make_user, auth_header, action, body):
    request_id = db_client.post(SUBMIT, headers=auth_header(make_user())).get_json()["request"]["id"]
    admin_user = make_user(role=Role.ADMIN)
    admin = connect({"token": token_for(admin_user)})

    response = db_client.post(f"{ADMIN}/{request_id}/{action}", json=body,
                              headers=auth_header(admin_user))

    assert response.status_code == 200
    assert events(admin) == [AUTHOR_REQUESTS_CHANGED]


def test_admins_are_notified_when_user_is_deleted(db_client, connect, make_user, auth_header):
    user = make_user()
    db_client.post(SUBMIT, headers=auth_header(user))
    admin_user = make_user(role=Role.ADMIN)
    admin = connect({"token": token_for(admin_user)})

    response = db_client.delete(f"/api/admin/users/{user.id}", headers=auth_header(admin_user))

    assert response.status_code == 200
    assert events(admin) == [AUTHOR_REQUESTS_CHANGED]
