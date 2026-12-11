"""Čuvanje i brisanje slika koje korisnici šalju.

Slika se čuva na disku u UPLOAD_FOLDER/<kategorija>/, a u bazu ide samo
putanja /api/uploads/<kategorija>/<ime>. Funkcije su opšte: koriste ih profil,
a mogu i lokacije, ulovi i komentari.
"""
import uuid
from pathlib import Path

from flask import current_app

MAX_IMAGE_BYTES = 2 * 1024 * 1024
URL_PREFIX = "/api/uploads/"


class InvalidImageError(Exception):
    """Fajl nije dozvoljena slika; poruka je namenjena korisniku."""


def _detect_extension(content: bytes) -> str | None:
    """Tip se čita iz prvih bajtova fajla, jer ime i Content-Type šalje klijent."""
    if content.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if content.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if content[:4] == b"RIFF" and content[8:12] == b"WEBP":
        return "webp"
    return None


def save_image(file, category: str) -> str:
    """Proverava i čuva sliku iz request.files; vraća putanju za bazu."""
    # Čita se najviše jedan bajt preko limita – dovoljno da se vidi da je prevelika.
    content = file.stream.read(MAX_IMAGE_BYTES + 1)
    if not content:
        raise InvalidImageError("Fajl je prazan.")
    if len(content) > MAX_IMAGE_BYTES:
        raise InvalidImageError("Slika može imati najviše 2 MB.")

    extension = _detect_extension(content)
    if extension is None:
        raise InvalidImageError("Dozvoljene su samo slike u formatu JPG, PNG ili WEBP.")

    folder = Path(current_app.config["UPLOAD_FOLDER"]) / category
    folder.mkdir(parents=True, exist_ok=True)
    # Ime je nasumično: korisničko ime fajla se nikad ne koristi.
    name = f"{uuid.uuid4().hex}.{extension}"
    (folder / name).write_bytes(content)
    return f"{URL_PREFIX}{category}/{name}"


def delete_image(url_path: str | None) -> None:
    """Briše sliku po putanji iz baze. Ako je nema, ne radi ništa."""
    if not url_path or not url_path.startswith(URL_PREFIX):
        return
    relative = url_path.removeprefix(URL_PREFIX)
    (Path(current_app.config["UPLOAD_FOLDER"]) / relative).unlink(missing_ok=True)
