"""Komande za terminal (`flask <komanda>`)."""
import os
from datetime import date

import click
from flask import Flask

from app.extensions import db
from app.models import Gender, Role, User


@click.command("create-admin")
def create_admin():
    """Pravi admin nalog iz ADMIN_EMAIL i ADMIN_PASSWORD (iz .env).

    Registracija uvek daje ulogu ribolovac, pa je ovo jedini način da nastane admin.
    Komanda se sme pokrenuti više puta: ako nalog već postoji, ništa ne menja.
    """
    email = os.environ.get("ADMIN_EMAIL", "").strip().lower()
    password = os.environ.get("ADMIN_PASSWORD", "")
    if not email or not password:
        raise click.ClickException("Postavi ADMIN_EMAIL i ADMIN_PASSWORD u .env fajlu.")

    if User.query.filter_by(email=email).first():
        click.echo(f"Nalog {email} već postoji, ništa nije promenjeno.")
        return

    # Admin mora imati sva obavezna polja; vrednosti može da izmeni na profilu.
    admin = User(
        first_name="Admin",
        last_name="Platforme",
        email=email,
        date_of_birth=date(2000, 1, 1),
        gender=Gender.OTHER,
        country="Srbija",
        street="-",
        street_number="-",
        role=Role.ADMIN,
    )
    admin.set_password(password)
    db.session.add(admin)
    db.session.commit()
    click.echo(f"Admin nalog {email} je napravljen.")


def register_commands(app: Flask) -> None:
    app.cli.add_command(create_admin)
