"""Podaci za demo i odbranu (`flask seed`).

Svaki deo tima dodaje svoje podatke ovde, kao posebnu funkciju koju poziva
seed_database() (npr. C dodaje _seed_locations()).

Pravila:
- Sme se pokrenuti više puta: postojeći podaci se ne dupliraju i ne menjaju.
- Ništa se ne briše.
- Ne šalju se imejlovi ni WebSocket obaveštenja.
"""
from dataclasses import dataclass, field
from datetime import date, timedelta

from app.extensions import db
from app.models import AuthorRequest, Gender, RequestStatus, Role, User
from app.models.user import _utc_now

# Svi demo nalozi imaju istu lozinku (nije tajna – samo za demo).
DEFAULT_PASSWORD = "Ribolov123"

# (ime, prezime, email, datum rođenja, pol, država, ulica, broj, uloga)
DEMO_USERS = [
    ("Marko", "Petrović", "marko.petrovic@ribolov.local", date(1985, 4, 12), Gender.MALE,
     "Srbija", "Dunavska", "14", Role.AUTHOR),
    ("Jelena", "Ilić", "jelena.ilic@ribolov.local", date(1992, 9, 3), Gender.FEMALE,
     "Srbija", "Bulevar oslobođenja", "102", Role.AUTHOR),
    ("Dragan", "Šarić", "dragan.saric@ribolov.local", date(1978, 1, 27), Gender.MALE,
     "Srbija", "Kneza Miloša", "7a", Role.AUTHOR),
    ("Nikola", "Jovanović", "nikola.jovanovic@ribolov.local", date(1999, 6, 18), Gender.MALE,
     "Srbija", "Zmaj Jovina", "3", Role.FISHERMAN),
    ("Ana", "Stojanović", "ana.stojanovic@ribolov.local", date(2001, 11, 30), Gender.FEMALE,
     "Srbija", "Cara Dušana", "21", Role.FISHERMAN),
    ("Stefan", "Đorđević", "stefan.djordjevic@ribolov.local", date(1995, 2, 8), Gender.MALE,
     "Bosna i Hercegovina", "Kralja Petra I", "45", Role.FISHERMAN),
    ("Milica", "Kovačević", "milica.kovacevic@ribolov.local", date(1990, 7, 22), Gender.FEMALE,
     "Crna Gora", "Njegoševa", "9", Role.FISHERMAN),
    ("Luka", "Nikolić", "luka.nikolic@ribolov.local", date(2003, 3, 15), Gender.OTHER,
     "Srbija", "Vojvode Mišića", "bb", Role.FISHERMAN),
]


@dataclass
class SeedResult:
    created: list = field(default_factory=list)  # šta je napravljeno
    skipped: list = field(default_factory=list)  # šta je već postojalo


def seed_database(password: str = DEFAULT_PASSWORD) -> SeedResult:
    result = SeedResult()
    users = _seed_users(password, result)
    _seed_author_requests(users, result)
    db.session.commit()
    return result


def _seed_users(password: str, result: SeedResult) -> dict:
    """Pravi demo korisnike. Vraća {email: User} za sve demo naloge."""
    users = {}
    for (first, last, email, born, gender, country, street, number, role) in DEMO_USERS:
        user = User.query.filter_by(email=email).first()
        if user:
            result.skipped.append(f"korisnik {email}")
        else:
            user = User(
                first_name=first, last_name=last, email=email, date_of_birth=born,
                gender=gender, country=country, street=street, street_number=number,
                role=role,
            )
            user.set_password(password)
            db.session.add(user)
            result.created.append(f"{role.value}: {email}")
        users[email] = user
    db.session.flush()  # da novi korisnici dobiju id
    return users


def _seed_author_requests(users: dict, result: SeedResult) -> None:
    """Primeri sva tri stanja zahteva za ulogu autora.

    - Jelena (autor): odobren zahtev – zato je autor
    - Ana (ribolovac): odbijen zahtev, pa nov koji čeka odluku
    - Nikola (ribolovac): zahtev koji čeka odluku
    """
    now = _utc_now().replace(microsecond=0)
    examples = [
        ("jelena.ilic@ribolov.local", RequestStatus.APPROVED, None, 20),
        ("ana.stojanovic@ribolov.local", RequestStatus.REJECTED,
         "Molimo da prvo zabeležite nekoliko ulova na platformi.", 10),
        ("ana.stojanovic@ribolov.local", RequestStatus.PENDING, None, 2),
        ("nikola.jovanovic@ribolov.local", RequestStatus.PENDING, None, 1),
    ]
    for email, status, reason, days_ago in examples:
        user = users[email]
        exists = AuthorRequest.query.filter_by(user_id=user.id, status=status).first()
        if exists:
            result.skipped.append(f"zahtev {status.value} za {email}")
            continue
        created_at = now - timedelta(days=days_ago)
        db.session.add(AuthorRequest(
            user_id=user.id,
            status=status,
            rejection_reason=reason,
            created_at=created_at,
            decided_at=None if status == RequestStatus.PENDING else created_at + timedelta(days=1),
        ))
        result.created.append(f"zahtev {status.value} za {email}")
