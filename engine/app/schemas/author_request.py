"""Šeme za zahtev za ulogu autora."""
from marshmallow import Schema, fields, pre_load, validate

from app.models import RequestStatus
from app.schemas.user import REQUIRED, UserSchema


class RejectSchema(Schema):
    """Odbijanje zahteva: razlog je obavezan."""

    error_messages = {"unknown": "Nepoznato polje.", "type": "Neispravan format podataka."}

    reason = fields.String(
        required=True,
        error_messages={**REQUIRED, "invalid": "Mora biti tekst."},
        validate=validate.Length(min=1, max=500, error="Razlog mora imati od 1 do 500 karaktera."),
    )

    @pre_load
    def _strip_reason(self, data, **kwargs):
        if isinstance(data, dict) and isinstance(data.get("reason"), str):
            return {**data, "reason": data["reason"].strip()}
        return data


class AuthorRequestSchema(Schema):
    """Zahtev u odgovorima korisniku."""

    id = fields.Integer()
    status = fields.Enum(RequestStatus, by_value=True)
    rejection_reason = fields.String(allow_none=True)
    created_at = fields.DateTime(format="%Y-%m-%dT%H:%M:%S")
    decided_at = fields.DateTime(format="%Y-%m-%dT%H:%M:%S", allow_none=True)


class AdminAuthorRequestSchema(AuthorRequestSchema):
    """Admin uz zahtev vidi i ko ga je poslao."""

    user = fields.Nested(UserSchema)
