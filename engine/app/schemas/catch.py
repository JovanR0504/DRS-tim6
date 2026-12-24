"""Šeme za dnevnik ulova: validacija unosa i oblik ulova u odgovorima.

Oblik odgovora je opisan u docs/dnevnik-ulova-api.md.
"""
from datetime import date

from marshmallow import Schema, ValidationError, fields, pre_load, validate

from app.schemas.location import LocationAuthorSchema
from app.schemas.user import REQUIRED, _text


def _not_in_future(value: date) -> None:
    if value > date.today():
        raise ValidationError("Datum ulova ne sme biti u budućnosti.")


def _positive_number(maximum: float, unit: str) -> fields.Float:
    """Obavezan broj veći od 0 (NaN i beskonačno marshmallow sam odbija)."""
    return fields.Float(
        required=True,
        error_messages={**REQUIRED, "invalid": "Mora biti broj."},
        validate=validate.Range(
            min=0, min_inclusive=False, max=maximum,
            error=f"Mora biti veće od 0 i najviše {maximum:g} {unit}.",
        ),
    )


class CatchInputSchema(Schema):
    """Novi ulov. Korisnik se ne šalje: uzima se iz prijave."""

    error_messages = {"unknown": "Nepoznato polje.", "type": "Neispravan format podataka."}

    location_id = fields.Integer(
        required=True,
        strict=True,  # "5" i 5.0 nisu ID
        error_messages={**REQUIRED, "invalid": "Mora biti ceo broj."},
    )
    species = _text(60)
    weight_kg = _positive_number(999.99, "kg")
    length_cm = _positive_number(999.9, "cm")
    caught_on = fields.Date(
        required=True,
        error_messages={**REQUIRED, "invalid": "Datum mora biti u formatu GGGG-MM-DD."},
        validate=_not_in_future,
    )

    @pre_load
    def _strip_strings(self, data, **kwargs):
        """Uklanja razmake sa krajeva, da "   " ne prođe kao vrsta ribe."""
        if not isinstance(data, dict):
            return data
        return {key: value.strip() if isinstance(value, str) else value
                for key, value in data.items()}


class CatchUpdateSchema(CatchInputSchema):
    """Izmena ulova: šalju se samo polja koja se menjaju; lokacija se ne menja."""

    def __init__(self, **kwargs):
        super().__init__(partial=True, exclude=("location_id",), **kwargs)


class CatchLocationSchema(Schema):
    """Kratak prikaz lokacije uz ulov."""

    id = fields.Integer()
    name = fields.String()


class CatchSchema(Schema):
    """Ulov u JSON odgovorima. "user" je onaj ko ga je upisao (bez emaila i adrese)."""

    id = fields.Integer()
    location = fields.Nested(CatchLocationSchema)
    user = fields.Nested(LocationAuthorSchema)
    species = fields.String()
    weight_kg = fields.Float()
    length_cm = fields.Float()
    caught_on = fields.Date()
    image = fields.String(allow_none=True)
    created_at = fields.DateTime(format="%Y-%m-%dT%H:%M:%S")
