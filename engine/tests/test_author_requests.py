"""Testovi za zahtev za ulogu autora (korisničke i admin rute)."""
import pytest

from app.extensions import db
from app.models import AuthorRequest, Role

SUBMIT = "/api/author-requests"
MINE = "/api/author-requests/me"
ADMIN = "/api/admin/author-requests"


@pytest.fixture
def admin_header(make_user, auth_header):
    return auth_header(make_user(role=Role.ADMIN))


@pytest.fixture
def fisherman(make_user, auth_header):
    """(korisnik, zaglavlje) za ribolovca."""
    user = make_user()
    return user, auth_header(user)


def submit(client, headers):
    response = client.post(SUBMIT, headers=headers)
    assert response.status_code == 201
    return response.get_json()["request"]["id"]


# ---------------------------------------------------------------- korisnik

def test_fisherman_submits_request(db_client, fisherman):
    _, headers = fisherman

    response = db_client.post(SUBMIT, headers=headers)

    assert response.status_code == 201
    body = response.get_json()["request"]
    assert body["status"] == "pending"
    assert body["rejection_reason"] is None
    assert body["decided_at"] is None


def test_second_pending_request_returns_409(db_client, fisherman):
    _, headers = fisherman
    submit(db_client, headers)

    response = db_client.post(SUBMIT, headers=headers)

    assert response.status_code == 409
    assert AuthorRequest.query.count() == 1


@pytest.mark.parametrize("role", [Role.AUTHOR, Role.ADMIN])
def test_only_fisherman_can_submit(db_client, make_user, auth_header, role):
    response = db_client.post(SUBMIT, headers=auth_header(make_user(role=role)))

    assert response.status_code == 403


def test_submit_without_token_returns_401(db_client):
    assert db_client.post(SUBMIT).status_code == 401
    assert db_client.get(MINE).status_code == 401


def test_my_request_is_null_when_never_sent(db_client, fisherman):
    response = db_client.get(MINE, headers=fisherman[1])

    assert response.status_code == 200
    assert response.get_json() == {"request": None}


def test_user_sees_only_own_request(db_client, make_user, auth_header, fisherman):
    submit(db_client, fisherman[1])

    response = db_client.get(MINE, headers=auth_header(make_user()))

    assert response.get_json() == {"request": None}


# ------------------------------------------------------------------- admin

def test_admin_lists_pending_requests_oldest_first(
    db_client, make_user, auth_header, admin_header
):
    first, second = make_user(), make_user()
    submit(db_client, auth_header(first))
    submit(db_client, auth_header(second))

    response = db_client.get(ADMIN, headers=admin_header)

    assert response.status_code == 200
    items = response.get_json()["requests"]
    assert [item["user"]["id"] for item in items] == [first.id, second.id]
    assert "password_hash" not in items[0]["user"]


def test_invalid_status_filter_returns_400(db_client, admin_header):
    assert db_client.get(f"{ADMIN}?status=x", headers=admin_header).status_code == 400


def test_approve_makes_user_author(db_client, fisherman, admin_header):
    user, headers = fisherman
    request_id = submit(db_client, headers)

    response = db_client.post(f"{ADMIN}/{request_id}/approve", headers=admin_header)

    assert response.status_code == 200
    assert response.get_json()["request"]["status"] == "approved"
    assert response.get_json()["request"]["decided_at"]
    # Isti token odmah važi sa novom ulogom.
    me = db_client.get("/api/auth/me", headers=headers)
    assert me.get_json()["user"]["role"] == "author"
    assert db_client.get(ADMIN, headers=admin_header).get_json() == {"requests": []}


def test_reject_saves_reason_and_allows_new_request(db_client, fisherman, admin_header):
    user, headers = fisherman
    request_id = submit(db_client, headers)

    response = db_client.post(
        f"{ADMIN}/{request_id}/reject",
        json={"reason": "  Premalo podataka. "},
        headers=admin_header,
    )

    assert response.status_code == 200
    mine = db_client.get(MINE, headers=headers).get_json()["request"]
    assert mine["status"] == "rejected"
    assert mine["rejection_reason"] == "Premalo podataka."
    assert db_client.get("/api/auth/me", headers=headers).get_json()["user"]["role"] == "fisherman"
    new_id = submit(db_client, headers)
    assert db_client.get(MINE, headers=headers).get_json()["request"]["id"] == new_id


@pytest.mark.parametrize(
    "body",
    [{}, {"reason": "   "}, {"reason": "x" * 501}, {"reason": 5}, {"reason": "ok", "x": 1}],
)
def test_reject_with_invalid_body_returns_400(db_client, fisherman, admin_header, body):
    request_id = submit(db_client, fisherman[1])

    response = db_client.post(f"{ADMIN}/{request_id}/reject", json=body, headers=admin_header)

    assert response.status_code == 400
    assert db.session.get(AuthorRequest, request_id).status.value == "pending"


def test_reject_without_json_returns_400(db_client, fisherman, admin_header):
    request_id = submit(db_client, fisherman[1])

    response = db_client.post(f"{ADMIN}/{request_id}/reject", headers=admin_header)

    assert response.status_code == 400


@pytest.mark.parametrize("first_action", ["approve", "reject"])
def test_decided_request_cannot_be_decided_again(
    db_client, fisherman, admin_header, first_action
):
    request_id = submit(db_client, fisherman[1])
    body = {"reason": "Razlog."}

    def decide(action):
        return db_client.post(
            f"{ADMIN}/{request_id}/{action}",
            json=body if action == "reject" else None,
            headers=admin_header,
        )

    assert decide(first_action).status_code == 200
    assert decide("approve").status_code == 409
    assert decide("reject").status_code == 409


def test_unknown_request_returns_404(db_client, admin_header):
    assert db_client.post(f"{ADMIN}/999/approve", headers=admin_header).status_code == 404


@pytest.mark.parametrize("role", [Role.FISHERMAN, Role.AUTHOR])
def test_admin_routes_are_forbidden_for_others(db_client, make_user, auth_header, role):
    headers = auth_header(make_user(role=role))

    assert db_client.get(ADMIN, headers=headers).status_code == 403
    assert db_client.post(f"{ADMIN}/1/approve", headers=headers).status_code == 403
    assert db_client.post(f"{ADMIN}/1/reject", headers=headers).status_code == 403


def test_deleting_user_deletes_requests(db_client, fisherman):
    user, headers = fisherman
    submit(db_client, headers)

    db.session.delete(user)
    db.session.commit()

    assert AuthorRequest.query.count() == 0
