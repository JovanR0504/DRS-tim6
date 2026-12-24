"""REST API rute, organizovane kao Flask blueprint-i.

Svaka celina ima svoj fajl (auth.py, users.py, locations.py...) i
registruje se u register_blueprints. Sve rute počinju sa /api.
"""
from flask import Flask


def register_blueprints(app: Flask) -> None:
    from app.routes.admin_users import bp as admin_users_bp
    from app.routes.auth import bp as auth_bp
    from app.routes.author_requests import admin_bp as admin_author_requests_bp
    from app.routes.author_requests import bp as author_requests_bp
    from app.routes.catches import bp as catches_bp
    from app.routes.health import bp as health_bp
    from app.routes.location_comments import bp as location_comments_bp
    from app.routes.location_favorites import bp as location_favorites_bp
    from app.routes.location_ratings import bp as location_ratings_bp
    from app.routes.locations import bp as locations_bp
    from app.routes.uploads import bp as uploads_bp
    from app.routes.users import bp as users_bp

    app.register_blueprint(health_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(users_bp)
    app.register_blueprint(uploads_bp)
    app.register_blueprint(author_requests_bp)
    app.register_blueprint(admin_author_requests_bp)
    app.register_blueprint(admin_users_bp)
    app.register_blueprint(locations_bp)
    app.register_blueprint(location_ratings_bp)
    app.register_blueprint(location_favorites_bp)
    app.register_blueprint(location_comments_bp)
    app.register_blueprint(catches_bp)
