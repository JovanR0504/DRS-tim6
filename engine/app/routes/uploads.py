"""Isporuka sačuvanih slika: /api/uploads/<kategorija>/<ime>.

Rute su javne jer <img> ne može da pošalje JWT; imena fajlova su nasumična.
"""
from pathlib import Path

from flask import Blueprint, current_app, jsonify, send_from_directory
from werkzeug.exceptions import NotFound

bp = Blueprint("uploads", __name__, url_prefix="/api/uploads")

# Nova vrsta slika (npr. "locations") dodaje se ovde.
CATEGORIES = {"profiles", "locations", "catches"}


@bp.get("/<category>/<filename>")
def get_image(category, filename):
    if category in CATEGORIES:
        folder = Path(current_app.config["UPLOAD_FOLDER"]) / category
        try:
            # send_from_directory ne dozvoljava izlazak iz foldera ("../").
            response = send_from_directory(folder, filename)
        except NotFound:
            pass
        else:
            # Pregledač ne sme sam da pogađa tip fajla.
            response.headers["X-Content-Type-Options"] = "nosniff"
            return response
    return jsonify(error="Slika ne postoji."), 404
