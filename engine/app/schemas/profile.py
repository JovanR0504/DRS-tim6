"""Šeme za izmenu profila i promenu lozinke.

Pravila za polja se nasleđuju iz RegisterSchema, da bi registracija i izmena
profila uvek proveravale podatke na isti način.
"""
from marshmallow import Schema, fields, pre_load, validate

from app.schemas.user import REQUIRED, RegisterSchema

_PASSWORD_ERRORS = {**REQUIRED, "invalid": "Mora biti tekst."}


def _current_password(required: bool) -> fields.String:
    return fields.String(
        required=required,
        load_only=True,
        error_messages=_PASSWORD_ERRORS,
        validate=validate.Length(min=1, error="Obavezno polje."),
    )


class ProfileUpdateSchema(RegisterSchema):
    """Izmena profila: šalju se samo polja koja se menjaju.

    Lozinka se ovde ne menja, a "role" i ostala nepoznata polja izazivaju grešku.
    current_password je potrebna samo kada se menja email (proverava servis).
    """

    current_password = _current_password(required=False)

    def __init__(self, **kwargs):
        super().__init__(partial=True, exclude=("password",), **kwargs)

    @pre_load
    def _strip_strings(self, data, **kwargs):
        """Kao pri registraciji, ali se ni trenutna lozinka ne dira."""
        if not isinstance(data, dict):
            return data
        return {
            key: value.strip() if isinstance(value, str) and key != "current_password" else value
            for key, value in data.items()
        }


class PasswordChangeSchema(Schema):
    """Promena lozinke. Nova lozinka mora da ispuni ista pravila kao pri registraciji."""

    error_messages = {"unknown": "Nepoznato polje.", "type": "Neispravan format podataka."}

    current_password = _current_password(required=True)
    new_password = fields.String(
        required=True,
        load_only=True,
        error_messages=_PASSWORD_ERRORS,
        validate=RegisterSchema().fields["password"].validators,
    )
