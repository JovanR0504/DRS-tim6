"""Šeme za komentare na lokacije: validacija unosa i oblik komentara u odgovorima.

Oblik odgovora je opisan u docs/lokacije-api.md.
"""
from marshmallow import Schema, fields, pre_load

from app.schemas.location import LocationAuthorSchema
from app.schemas.user import _text


class CommentInputSchema(Schema):
    """Naslov i tekst komentara. Slika se šalje posebnom rutom."""

    error_messages = {"unknown": "Nepoznato polje.", "type": "Neispravan format podataka."}

    title = _text(100)
    text = _text(2000)

    @pre_load
    def _strip_strings(self, data, **kwargs):
        """Uklanja razmake sa krajeva, da "   " ne prođe kao naslov ili tekst."""
        if not isinstance(data, dict):
            return data
        return {key: value.strip() if isinstance(value, str) else value
                for key, value in data.items()}


class CommentUpdateSchema(CommentInputSchema):
    """Izmena komentara: šalju se samo polja koja se menjaju."""

    def __init__(self, **kwargs):
        super().__init__(partial=True, **kwargs)


class CommentSchema(Schema):
    """Komentar u JSON odgovorima. "user" je onaj ko je napisao komentar."""

    id = fields.Integer()
    location_id = fields.Integer()
    user = fields.Nested(LocationAuthorSchema)  # isti kratak prikaz: bez emaila i adrese
    title = fields.String()
    text = fields.String()
    image = fields.String(allow_none=True)
    created_at = fields.DateTime(format="%Y-%m-%dT%H:%M:%S")
    updated_at = fields.DateTime(format="%Y-%m-%dT%H:%M:%S")
