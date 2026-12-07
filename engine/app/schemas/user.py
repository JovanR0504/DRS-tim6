"""Šeme za korisnika: validacija registracije i oblik korisnika u odgovorima.

Oblik odgovora je dogovoren u docs/auth-api.md – ne menjati bez dogovora tima.
"""
from datetime import date

from marshmallow import Schema, ValidationError, fields, pre_load, validate

from app.models import Gender, Role

REQUIRED = {"required": "Obavezno polje.", "null": "Obavezno polje."}


def _text(max_length: int) -> fields.String:
    """Obavezno tekstualno polje sa najviše max_length karaktera."""
    return fields.String(
        required=True,
        error_messages={**REQUIRED, "invalid": "Mora biti tekst."},
        validate=validate.Length(
            min=1, max=max_length, error=f"Mora imati od 1 do {max_length} karaktera."
        ),
    )


def _not_in_future(value: date) -> None:
    if value > date.today():
        raise ValidationError("Datum rođenja ne sme biti u budućnosti.")


class RegisterSchema(Schema):
    """Podaci koje korisnik šalje pri registraciji.

    Nepoznata polja (npr. "role") izazivaju grešku – uloga se ne bira pri registraciji.
    """

    error_messages = {"unknown": "Nepoznato polje.", "type": "Neispravan format podataka."}

    first_name = _text(50)
    last_name = _text(50)
    email = fields.Email(
        required=True,
        error_messages={**REQUIRED, "invalid": "Neispravna email adresa."},
        validate=validate.Length(max=120, error="Email može imati najviše 120 karaktera."),
    )
    password = fields.String(
        required=True,
        load_only=True,
        error_messages=REQUIRED,
        validate=[
            validate.Length(min=8, max=128, error="Lozinka mora imati od 8 do 128 karaktera."),
            validate.Regexp(
                r"^(?=.*[A-Za-z])(?=.*\d)",
                error="Lozinka mora sadržati bar jedno slovo i bar jednu cifru.",
            ),
        ],
    )
    date_of_birth = fields.Date(
        required=True,
        error_messages={**REQUIRED, "invalid": "Datum mora biti u formatu GGGG-MM-DD."},
        validate=_not_in_future,
    )
    gender = fields.Enum(
        Gender,
        by_value=True,
        required=True,
        error_messages={**REQUIRED, "unknown": "Pol mora biti: male, female ili other."},
    )
    country = _text(60)
    street = _text(100)
    street_number = _text(10)

    @pre_load
    def _strip_strings(self, data, **kwargs):
        """Uklanja razmake sa krajeva teksta, da "   " ne prođe kao popunjeno polje.

        Lozinka se ne dira – razmak može biti deo lozinke.
        """
        if not isinstance(data, dict):
            return data
        return {
            key: value.strip() if isinstance(value, str) and key != "password" else value
            for key, value in data.items()
        }


class LoginSchema(Schema):
    """Podaci za prijavu. Format emaila se ovde ne proverava: pogrešan email je
    samo neuspešna prijava (401) i računa se u pokušaje."""

    error_messages = {"unknown": "Nepoznato polje.", "type": "Neispravan format podataka."}

    email = fields.String(
        required=True,
        error_messages={**REQUIRED, "invalid": "Mora biti tekst."},
        validate=validate.Length(min=1, error="Obavezno polje."),
    )
    password = fields.String(
        required=True,
        load_only=True,
        error_messages={**REQUIRED, "invalid": "Mora biti tekst."},
        validate=validate.Length(min=1, error="Obavezno polje."),
    )


class UserSchema(Schema):
    """Korisnik u JSON odgovorima. Nikad ne sadrži lozinku ni heš."""

    id = fields.Integer()
    first_name = fields.String()
    last_name = fields.String()
    email = fields.String()
    date_of_birth = fields.Date()
    gender = fields.Enum(Gender, by_value=True)
    country = fields.String()
    street = fields.String()
    street_number = fields.String()
    role = fields.Enum(Role, by_value=True)
    profile_image = fields.String(allow_none=True)
    created_at = fields.DateTime(format="%Y-%m-%dT%H:%M:%S")


def first_errors(messages: dict) -> dict:
    """Marshmallow vraća listu grešaka po polju; klijentu šaljemo prvu."""
    return {
        field: errors[0] if isinstance(errors, list) else errors
        for field, errors in messages.items()
    }
