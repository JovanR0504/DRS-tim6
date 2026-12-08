"""Zajednička podešavanja za pytest.

Dve vrste fixture-a:
- `app` / `client`  – bez baze i Redis-a (brzi testovi, rade uvek)
- `db_app` / `db_client` – sa pravom test bazom (TEST_DATABASE_URL) i Redis bazom 15;
  ako one nisu dostupne, takvi testovi se PRESKAČU uz objašnjenje.
  Pokreni ih sa: docker compose up -d mysql redis
"""
import os

# Config čita ove promenljive pri uvozu, pa ih postavljamo pre uvoza aplikacije.
os.environ.setdefault("DATABASE_URL", "mysql+pymysql://test:test@localhost:3307/test")
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/15")
os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key-for-pytest-only-32b")

import pytest  # noqa: E402
from sqlalchemy import text  # noqa: E402

from app import create_app  # noqa: E402
from app.config import TestConfig  # noqa: E402
from app.extensions import db, get_redis  # noqa: E402


@pytest.fixture
def app():
    return create_app(TestConfig)


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture(scope="session")
def _test_database():
    """Jednom po pokretanju: proveri bazu/Redis i napravi tabele u test bazi."""
    if not os.environ.get("TEST_DATABASE_URL"):
        pytest.skip("TEST_DATABASE_URL nije postavljen u .env")

    app = create_app(TestConfig)
    with app.app_context():
        try:
            db.session.execute(text("SELECT 1"))
            get_redis().ping()
        except Exception as exc:  # baza ili Redis nisu pokrenuti
            pytest.skip(f"Test baza ili Redis nisu dostupni ({exc.__class__.__name__}). "
                        "Pokreni: docker compose up -d mysql redis")
        db.drop_all()
        db.create_all()
    return app


@pytest.fixture
def db_app(_test_database):
    """Aplikacija sa praznom test bazom i praznim test Redis-om za svaki test."""
    app = _test_database
    with app.app_context():
        for table in reversed(db.metadata.sorted_tables):
            db.session.execute(table.delete())
        db.session.commit()
        get_redis().flushdb()
        yield app
        db.session.remove()


@pytest.fixture
def db_client(db_app):
    return db_app.test_client()


# ------------------------------------------------------------ pomoćne funkcije
# Koriste ih testovi svih delova (B, C...) kada treba prijavljen korisnik sa ulogom.

@pytest.fixture
def make_user(db_app):
    """Pravi korisnika direktno u test bazi: make_user(role=Role.AUTHOR)."""
    from datetime import date

    from app.models import Gender, Role, User

    counter = {"n": 0}

    def _make(role=Role.FISHERMAN, email=None, password="tajna123"):
        counter["n"] += 1
        user = User(
            first_name="Test",
            last_name=f"Korisnik{counter['n']}",
            email=email or f"korisnik{counter['n']}@example.com",
            date_of_birth=date(2000, 1, 1),
            gender=Gender.OTHER,
            country="Srbija",
            street="Test",
            street_number="1",
            role=role,
        )
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        return user

    return _make


@pytest.fixture
def auth_header():
    """auth_header(user) -> {"Authorization": "Bearer <token>"} za tog korisnika."""
    from flask_jwt_extended import create_access_token

    def _header(user):
        token = create_access_token(identity=str(user.id), additional_claims={"role": user.role.value})
        return {"Authorization": f"Bearer {token}"}

    return _header
