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
