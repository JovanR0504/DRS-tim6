"""Šeme za ribolovne lokacije: validacija unosa i oblik lokacije u odgovorima.

Oblik odgovora je opisan u docs/lokacije-api.md.
"""
from marshmallow import Schema, ValidationError, fields, pre_load, validate

from app.models import Difficulty, WaterType
from app.schemas.user import REQUIRED, _text

MAX_FISH = 10  # razumna granica za broj ciljnih riba jedne lokacije


def _number(field_class, minimum, maximum, message):
    """Obavezan broj u opsegu [minimum, maximum]."""
    return field_class(
        required=True,
        # "special": NaN i beskonačno nisu koordinate
        error_messages={**REQUIRED, "invalid": "Mora biti broj.", "special": "Mora biti broj."},
        validate=validate.Range(min=minimum, max=maximum, error=message),
    )


def _flag() -> fields.Boolean:
    """Oznaka (da/ne). Ako se ne pošalje pri dodavanju, vrednost je false."""
    return fields.Boolean(
        load_default=False,
        error_messages={"invalid": "Mora biti true ili false.", "null": "Mora biti true ili false."},
    )


def _unique_fish(names: list[str]) -> None:
    # Velika i mala slova se ne razlikuju: "Šaran" i "šaran" su ista riba.
    seen = set()
    for name in names:
        key = name.casefold()
        if key in seen:
            raise ValidationError(f"Riba \"{name}\" je navedena više puta.")
        seen.add(key)


class LocationInputSchema(Schema):
    """Podaci koje autor šalje pri dodavanju lokacije.

    Slika se ne šalje ovde, nego posebnom rutom (multipart). Nepoznata polja
    (npr. "author_id") izazivaju grešku – autor je uvek prijavljeni korisnik.
    """

    error_messages = {"unknown": "Nepoznato polje.", "type": "Neispravan format podataka."}

    name = _text(120)
    latitude = _number(fields.Float, -90, 90, "Geografska širina mora biti od -90 do 90.")
    longitude = _number(fields.Float, -180, 180, "Geografska dužina mora biti od -180 do 180.")
    water_type = fields.Enum(
        WaterType,
        by_value=True,
        required=True,
        error_messages={
            **REQUIRED,
            "unknown": "Tip vode mora biti: " + ", ".join(w.value for w in WaterType) + ".",
        },
    )
    fish_species = fields.List(
        _text(60),
        required=True,
        error_messages={**REQUIRED, "invalid": "Mora biti lista naziva riba."},
        validate=[
            validate.Length(
                min=1, max=MAX_FISH, error=f"Unesite od 1 do {MAX_FISH} ciljnih riba."
            ),
            _unique_fish,
        ],
    )
    season = _text(100)
    time_of_day = _text(100)
    trip_duration = _text(50)
    difficulty = fields.Enum(
        Difficulty,
        by_value=True,
        required=True,
        error_messages={
            **REQUIRED,
            "unknown": "Težina mora biti: beginner, intermediate ili advanced.",
        },
    )
    recommended_anglers = fields.Integer(
        required=True,
        strict=True,  # 2.5 ili "2" nisu ispravan broj ribolovaca
        error_messages={**REQUIRED, "invalid": "Mora biti ceo broj."},
        validate=validate.Range(min=1, max=50, error="Mora biti od 1 do 50."),
    )
    equipment = _text(2000)
    technique = _text(2000)
    night_fishing = _flag()
    free = _flag()
    kid_friendly = _flag()
    permit_required = _flag()

    @pre_load
    def _strip_strings(self, data, **kwargs):
        """Uklanja razmake sa krajeva teksta (i u listi riba), da "   " ne prođe kao unos."""
        if not isinstance(data, dict):
            return data

        def strip(value):
            if isinstance(value, str):
                return value.strip()
            if isinstance(value, list):
                return [strip(item) for item in value]
            return value

        return {key: strip(value) for key, value in data.items()}


class LocationUpdateSchema(LocationInputSchema):
    """Izmena lokacije: šalju se samo polja koja se menjaju, sa istim pravilima."""

    def __init__(self, **kwargs):
        super().__init__(partial=True, **kwargs)


class LocationAuthorSchema(Schema):
    """Kratak prikaz autora uz lokaciju (bez emaila i adrese)."""

    id = fields.Integer()
    first_name = fields.String()
    last_name = fields.String()
    profile_image = fields.String(allow_none=True)


class LocationSchema(Schema):
    """Lokacija u JSON odgovorima."""

    id = fields.Integer()
    author = fields.Nested(LocationAuthorSchema)
    name = fields.String()
    latitude = fields.Float()
    longitude = fields.Float()
    water_type = fields.Enum(WaterType, by_value=True)
    fish_species = fields.List(fields.String())
    season = fields.String()
    time_of_day = fields.String()
    trip_duration = fields.String()
    difficulty = fields.Enum(Difficulty, by_value=True)
    recommended_anglers = fields.Integer()
    equipment = fields.String()
    technique = fields.String()
    image = fields.String(allow_none=True)
    night_fishing = fields.Boolean()
    free = fields.Boolean()
    kid_friendly = fields.Boolean()
    permit_required = fields.Boolean()
    average_rating = fields.Method("_average")
    rating_count = fields.Integer()
    favorite_count = fields.Integer()
    comment_count = fields.Integer()
    created_at = fields.DateTime(format="%Y-%m-%dT%H:%M:%S")
    updated_at = fields.DateTime(format="%Y-%m-%dT%H:%M:%S")

    def _average(self, location):
        return rating_summary(location)["average_rating"]


def rating_summary(location) -> dict:
    """Prosek (zaokružen na 2 decimale, null ako nema ocena) i broj ocena lokacije."""
    average = location.average_rating
    return {
        "average_rating": round(float(average), 2) if average is not None else None,
        "rating_count": location.rating_count or 0,
    }


class RatingSchema(Schema):
    """Ocena koju korisnik daje lokaciji."""

    error_messages = {"unknown": "Nepoznato polje.", "type": "Neispravan format podataka."}

    value = fields.Integer(
        required=True,
        strict=True,  # 4.5 ili "4" nisu ispravna ocena
        error_messages={**REQUIRED, "invalid": "Ocena mora biti ceo broj."},
        validate=validate.Range(min=1, max=5, error="Ocena mora biti od 1 do 5."),
    )
