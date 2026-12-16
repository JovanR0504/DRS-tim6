"""Testovi za podatke za demo (app/seed.py i `flask seed`)."""
from app.models import AuthorRequest, RequestStatus, Role, User
from app.seed import DEFAULT_PASSWORD, DEMO_USERS, seed_database


def count_by_role(role):
    return User.query.filter_by(role=role).count()


def test_seed_creates_users_with_roles(db_app):
    seed_database()

    assert User.query.count() == len(DEMO_USERS)
    assert count_by_role(Role.AUTHOR) == 3
    assert count_by_role(Role.FISHERMAN) == 5


def test_seed_users_can_log_in(db_client):
    seed_database()

    response = db_client.post(
        "/api/auth/login",
        json={"email": "marko.petrovic@ribolov.local", "password": DEFAULT_PASSWORD},
    )

    assert response.status_code == 200
    assert response.get_json()["user"]["role"] == "author"


def test_seed_creates_requests_in_every_state(db_app):
    seed_database()

    statuses = [r.status for r in AuthorRequest.query.all()]
    assert statuses.count(RequestStatus.PENDING) == 2
    assert statuses.count(RequestStatus.APPROVED) == 1
    assert statuses.count(RequestStatus.REJECTED) == 1
    rejected = AuthorRequest.query.filter_by(status=RequestStatus.REJECTED).one()
    assert rejected.rejection_reason
    assert rejected.decided_at is not None


def test_seed_twice_does_not_duplicate(db_app):
    first = seed_database()
    second = seed_database()

    assert User.query.count() == len(DEMO_USERS)
    assert AuthorRequest.query.count() == 4
    assert second.created == []
    assert len(second.skipped) == len(first.created)


def test_seed_does_not_change_existing_user(db_app, make_user):
    make_user(role=Role.FISHERMAN, email="marko.petrovic@ribolov.local", password="mojalozinka1")

    seed_database()

    marko = User.query.filter_by(email="marko.petrovic@ribolov.local").one()
    assert marko.role == Role.FISHERMAN
    assert marko.check_password("mojalozinka1")


def test_seed_command_also_creates_admin(db_app, monkeypatch):
    monkeypatch.setenv("ADMIN_EMAIL", "admin@test.local")
    monkeypatch.setenv("ADMIN_PASSWORD", "adminlozinka1")

    result = db_app.test_cli_runner().invoke(args=["seed"])

    assert result.exit_code == 0, result.output
    assert "Lozinka za sve demo naloge" in result.output
    assert User.query.filter_by(email="admin@test.local", role=Role.ADMIN).count() == 1
