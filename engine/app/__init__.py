"""Engine servis – Flask app factory."""
from flask import Flask, jsonify

from app.config import Config
from app.extensions import cors, db, init_redis, jwt, migrate, socketio


def create_app(config_class=Config) -> Flask:
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Povezivanje ekstenzija sa aplikacijom
    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    init_redis(app)
    client_url = app.config["CLIENT_URL"]
    cors.init_app(app, resources={r"/api/*": {"origins": [client_url]}})
    # WebSocket događaji se uvoze PRE init_app: tako ih SocketIO pamti i dodaje
    # svakoj novoj aplikaciji (testovi prave više aplikacija).
    from app import sockets  # noqa: F401

    socketio.init_app(app, cors_allowed_origins=[client_url], async_mode="threading")

    # Modeli moraju biti uvezeni da bi ih Flask-Migrate video
    from app import models  # noqa: F401

    # Registruje JWT pravila: crna lista, učitavanje korisnika, poruke za 401
    from app import security  # noqa: F401

    from app.routes import register_blueprints

    register_blueprints(app)

    @app.errorhandler(413)
    def _request_too_large(err):
        return jsonify(error="Poslati podaci su preveliki."), 413

    from app.commands import register_commands

    register_commands(app)

    return app
