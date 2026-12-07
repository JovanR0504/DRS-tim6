"""Flask ekstenzije, napravljene na jednom mestu.

Ovde se samo kreiraju objekti; povezuju se sa aplikacijom u create_app().
Ostatak koda ih uvozi odavde (npr. `from app.extensions import db`).
"""
import redis
from flask import current_app
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from flask_migrate import Migrate
from flask_socketio import SocketIO
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()
migrate = Migrate()
jwt = JWTManager()
cors = CORS()
socketio = SocketIO()


def init_redis(app):
    """Pravi Redis klijenta i čuva ga u app.extensions."""
    app.extensions["redis"] = redis.Redis.from_url(
        app.config["REDIS_URL"], decode_responses=True
    )


def get_redis() -> redis.Redis:
    """Redis klijent tekuće aplikacije (koristi se unutar zahteva)."""
    return current_app.extensions["redis"]
