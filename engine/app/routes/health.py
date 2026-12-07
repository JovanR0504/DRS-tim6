"""Provera da li servis radi.

/api/health        – Engine je pokrenut (ne dira bazu ni Redis).
/api/health/ready  – Engine može da priča sa bazom i Redis-om.
"""
from flask import Blueprint, jsonify
from sqlalchemy import text

from app.extensions import db, get_redis

bp = Blueprint("health", __name__, url_prefix="/api/health")


@bp.get("")
def health():
    return jsonify(status="ok")


@bp.get("/ready")
def ready():
    checks = {"database": False, "redis": False}

    try:
        db.session.execute(text("SELECT 1"))
        checks["database"] = True
    except Exception:  # baza nije dostupna
        db.session.rollback()

    try:
        checks["redis"] = bool(get_redis().ping())
    except Exception:  # Redis nije dostupan
        pass

    all_ok = all(checks.values())
    return jsonify(status="ok" if all_ok else "degraded", checks=checks), (
        200 if all_ok else 503
    )
