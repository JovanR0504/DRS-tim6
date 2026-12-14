"""Konfiguracija Engine servisa.

Sve vrednosti dolaze iz environment promenljivih (u lokalnom razvoju iz
.env fajla u korenu repoa). U kodu nema tajni.
"""
import os
from datetime import timedelta

from dotenv import load_dotenv

# Traži .env od ovog fajla naviše, pa nalazi .env u korenu repoa.
# U Docker-u promenljive već dolaze iz docker-compose-a, pa .env nije potreban.
load_dotenv()


def _required(name: str) -> str:
    """Vraća obaveznu promenljivu ili prijavljuje jasnu grešku pri pokretanju."""
    value = os.environ.get(name)
    if not value:
        raise RuntimeError(
            f"Nedostaje environment promenljiva {name}. "
            "Kopiraj .env.example u .env i popuni vrednosti."
        )
    return value


class Config:
    DEBUG = os.environ.get("FLASK_DEBUG", "0") == "1"
    TESTING = False

    # Baza (MySQL preko SQLAlchemy ORM-a)
    SQLALCHEMY_DATABASE_URI = _required("DATABASE_URL")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}

    # Redis (keš, blokade prijava, crna lista tokena)
    REDIS_URL = _required("REDIS_URL")

    # JWT
    JWT_SECRET_KEY = _required("JWT_SECRET_KEY")
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(
        minutes=int(os.environ.get("JWT_ACCESS_MINUTES", "60"))
    )

    # Zaštita prijave (Redis): broj dozvoljenih promašaja i trajanje blokade
    LOGIN_MAX_ATTEMPTS = int(os.environ.get("LOGIN_MAX_ATTEMPTS", "3"))
    LOGIN_BLOCK_MINUTES = int(os.environ.get("LOGIN_BLOCK_MINUTES", "15"))

    # Adresa React klijenta – jedina dozvoljena za CORS i WebSocket
    CLIENT_URL = os.environ.get("CLIENT_URL", "http://localhost:5173")

    # Imejl (šalje ga worker proces). Podrazumevano lokalni Mailpit bez lozinke.
    MAIL_SERVER = os.environ.get("MAIL_SERVER") or "localhost"
    MAIL_PORT = int(os.environ.get("MAIL_PORT") or "1025")
    MAIL_USERNAME = os.environ.get("MAIL_USERNAME", "")
    MAIL_PASSWORD = os.environ.get("MAIL_PASSWORD", "")
    MAIL_USE_TLS = os.environ.get("MAIL_USE_TLS", "0") == "1"
    MAIL_FROM = os.environ.get("MAIL_FROM") or "no-reply@ribolov.local"

    # Slike koje korisnici šalju; podrazumevano engine/uploads (u Docker-u /app/uploads)
    UPLOAD_FOLDER = os.path.abspath(
        os.environ.get("UPLOAD_FOLDER")
        or os.path.join(os.path.dirname(__file__), os.pardir, "uploads")
    )
    # Najveći zahtev koji server uopšte prima; veći odbija sa 413
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024


class TestConfig(Config):
    """Konfiguracija za automatske testove (pytest).

    Koristi posebnu bazu (TEST_DATABASE_URL) i Redis bazu 15, jer testovi
    brišu podatke. Ako TEST_DATABASE_URL nije postavljen, testovi kojima
    treba baza se preskaču.
    """

    TESTING = True
    # Namerno NIKAD ne pada nazad na DATABASE_URL: testovi brišu tabele.
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "TEST_DATABASE_URL", "mysql+pymysql://nema:nema@localhost:1/nema_test_baze"
    )
    REDIS_URL = os.environ.get("TEST_REDIS_URL", "redis://localhost:6379/15")
