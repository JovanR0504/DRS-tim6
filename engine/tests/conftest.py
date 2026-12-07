"""Zajednička podešavanja za pytest."""
import os

# Config čita ove promenljive pri uvozu, pa ih postavljamo pre uvoza aplikacije.
# Testovi koji ih koriste ne otvaraju stvarnu konekciju ka bazi ni Redis-u.
os.environ.setdefault("DATABASE_URL", "mysql+pymysql://test:test@localhost:3307/test")
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/15")
os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key-for-pytest-only-32b")

import pytest  # noqa: E402

from app import create_app  # noqa: E402
from app.config import TestConfig  # noqa: E402


@pytest.fixture
def app():
    return create_app(TestConfig)


@pytest.fixture
def client(app):
    return app.test_client()
