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
from app.models import (
    AuthorRequest, Catch, Difficulty, Gender, Location, LocationComment, LocationFavorite,
    LocationRating, RequestStatus, Role, User, WaterType,
)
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
    locations = _seed_locations(users, result)
    _seed_ratings(users, locations, result)
    _seed_favorites(users, locations, result)
    _seed_comments(users, locations, result)
    _seed_catches(users, locations, result)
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


# Demo lokacije (deo C). Ključ za proveru "već postoji" je (autor, naziv).
# Koordinate su približne, za prikaz na odbrani.
DEMO_LOCATIONS = [
    {
        "author": "marko.petrovic@ribolov.local",
        "name": "Dunav kod Banatske Palanke",
        "latitude": 44.823, "longitude": 21.341, "water_type": WaterType.RIVER,
        "fish_species": ["šaran", "smuđ", "som"],
        "season": "proleće i jesen", "time_of_day": "rano jutro", "trip_duration": "pola dana",
        "difficulty": Difficulty.INTERMEDIATE, "recommended_anglers": 2,
        "equipment": "Feeder štap 3,6 m, hranilica 60 g, crvi i kukuruz.",
        "technique": "Zabaciti 30–40 m u matici, hraniti na isto mesto svakih 10 minuta.",
        "night_fishing": True, "permit_required": True,
    },
    {
        "author": "marko.petrovic@ribolov.local",
        "name": "Srebrno jezero – plaža",
        "latitude": 44.765, "longitude": 21.423, "water_type": WaterType.LAKE,
        "fish_species": ["šaran", "babuška", "deverika"],
        "season": "leto", "time_of_day": "veče", "trip_duration": "ceo dan",
        "difficulty": Difficulty.BEGINNER, "recommended_anglers": 4,
        "equipment": "Plovak 2 g, udica br. 12, kukuruz i hleb.",
        "technique": "Pecati sa obale pored plaže, dubina 1,5–2 m, mamac blizu dna.",
        "free": True, "kid_friendly": True,
    },
    {
        "author": "jelena.ilic@ribolov.local",
        "name": "Kanal DTD kod Bačkog Jarka",
        "latitude": 45.367, "longitude": 19.866, "water_type": WaterType.CANAL,
        "fish_species": ["smuđ", "štuka"],
        "season": "jesen i zima", "time_of_day": "rano jutro", "trip_duration": "pola dana",
        "difficulty": Difficulty.ADVANCED, "recommended_anglers": 2,
        "equipment": "Spinning štap 2,4 m, gumene varalice 8–10 cm, džig glava 10–14 g.",
        "technique": "Vući varalicu uz dno skokovima, uz ivicu kanala i oko mosta.",
        "permit_required": True,
    },
    {
        "author": "jelena.ilic@ribolov.local",
        "name": "Tisa kod Titela",
        "latitude": 45.206, "longitude": 20.297, "water_type": WaterType.RIVER,
        "fish_species": ["som", "kečiga", "bucov"],
        "season": "leto", "time_of_day": "noć", "trip_duration": "više dana",
        "difficulty": Difficulty.ADVANCED, "recommended_anglers": 3,
        "equipment": "Jak štap za soma, upredena struna 0,40, bućka, glista i pijavica.",
        "technique": "Iz čamca, bućkanjem privući soma; mamac na 3–5 m dubine.",
        "night_fishing": True, "permit_required": True,
    },
    {
        "author": "dragan.saric@ribolov.local",
        "name": "Šljunkara Ada Ciganlija",
        "latitude": 44.787, "longitude": 20.412, "water_type": WaterType.GRAVEL_PIT,
        "fish_species": ["šaran", "amur"],
        "season": "proleće", "time_of_day": "popodne", "trip_duration": "pola dana",
        "difficulty": Difficulty.INTERMEDIATE, "recommended_anglers": 2,
        "equipment": "Šaranski štap, boile 20 mm, PVA kesice.",
        "technique": "Postaviti mamac uz rub trske, strpljivo čekati na signalizator.",
        "free": True,
    },
    {
        "author": "dragan.saric@ribolov.local",
        "name": "Bokokotorski zaliv – Perast",
        "latitude": 42.486, "longitude": 18.698, "water_type": WaterType.SEA,
        "fish_species": ["brancin", "orada", "lubin"],
        "season": "jesen", "time_of_day": "zalazak sunca", "trip_duration": "pola dana",
        "difficulty": Difficulty.INTERMEDIATE, "recommended_anglers": 2,
        "equipment": "Morski spinning štap, voblere 9–12 cm, sardela za mamac.",
        "technique": "Sa rive bacati vobler paralelno obali, sporo vući u sumrak.",
        "night_fishing": True, "free": True, "kid_friendly": True,
    },
]


def _seed_locations(users: dict, result: SeedResult) -> dict:
    """Pravi demo lokacije. Vraća {naziv: Location}."""
    locations = {}
    for data in DEMO_LOCATIONS:
        data = dict(data)  # kopija, da pop ne menja DEMO_LOCATIONS
        author = users[data.pop("author")]
        location = Location.query.filter_by(author_id=author.id, name=data["name"]).first()
        if location:
            result.skipped.append(f"lokacija {data['name']}")
        else:
            location = Location(author=author, **data)
            db.session.add(location)
            result.created.append(f"lokacija {data['name']}")
        locations[location.name] = location
    db.session.flush()
    return locations


# Kratka imena demo korisnika, da tabele ispod budu pregledne.
_U = {
    "marko": "marko.petrovic@ribolov.local",
    "jelena": "jelena.ilic@ribolov.local",
    "dragan": "dragan.saric@ribolov.local",
    "nikola": "nikola.jovanovic@ribolov.local",
    "ana": "ana.stojanovic@ribolov.local",
    "stefan": "stefan.djordjevic@ribolov.local",
    "milica": "milica.kovacevic@ribolov.local",
    "luka": "luka.nikolic@ribolov.local",
}

# (lokacija, {korisnik: ocena}) – autor nikad ne ocenjuje svoju lokaciju.
# Jedna lokacija namerno nema ocena, da se vidi i taj prikaz.
DEMO_RATINGS = [
    ("Dunav kod Banatske Palanke", {"nikola": 5, "ana": 4, "jelena": 5, "stefan": 4}),
    ("Srebrno jezero – plaža", {"ana": 5, "milica": 4, "luka": 3}),
    ("Kanal DTD kod Bačkog Jarka", {"marko": 3, "nikola": 4}),
    ("Tisa kod Titela", {"dragan": 5, "stefan": 5, "luka": 4}),
    ("Šljunkara Ada Ciganlija", {"nikola": 2, "milica": 3}),
]

# (lokacija, [korisnici koji su je dodali u omiljene])
DEMO_FAVORITES = [
    ("Dunav kod Banatske Palanke", ["nikola", "ana", "jelena"]),
    ("Srebrno jezero – plaža", ["ana", "luka"]),
    ("Tisa kod Titela", ["stefan"]),
    ("Bokokotorski zaliv – Perast", ["milica", "marko"]),
]

# (lokacija, korisnik, naslov, tekst, pre koliko dana) – komentarisati sme i autor.
DEMO_COMMENTS = [
    ("Dunav kod Banatske Palanke", "nikola", "Odličan smuđ",
     "Bio sam prošle subote, dva smuđa oko 2 kg na gumenu varalicu.", 6),
    ("Dunav kod Banatske Palanke", "marko", "Vodostaj",
     "Kad je Dunav visok, bolje je pecati bliže obali, u zavetrini.", 4),
    ("Srebrno jezero – plaža", "ana", "Super za decu",
     "Plitko i mirno, deca su uhvatila nekoliko babuški.", 3),
    ("Tisa kod Titela", "stefan", "Som od 18 kg",
     "Bućkanje radi, ali tek posle ponoći. Ponesite jaku lampu.", 2),
    ("Kanal DTD kod Bačkog Jarka", "marko", "Gužva vikendom",
     "Subotom je dosta ribolovaca kod mosta, bolje doći radnim danom.", 1),
]


def _seed_ratings(users: dict, locations: dict, result: SeedResult) -> None:
    for name, ratings in DEMO_RATINGS:
        location = locations[name]
        for short, value in ratings.items():
            user = users[_U[short]]
            if user.id == location.author_id:  # greška u DEMO_RATINGS, ne u bazi
                raise ValueError(f"Autor ne ocenjuje svoju lokaciju: {name}")
            if LocationRating.query.filter_by(location_id=location.id, user_id=user.id).first():
                result.skipped.append(f"ocena {short} za {name}")
                continue
            db.session.add(LocationRating(location_id=location.id, user_id=user.id, value=value))
            result.created.append(f"ocena {short} za {name}")


def _seed_favorites(users: dict, locations: dict, result: SeedResult) -> None:
    for name, shorts in DEMO_FAVORITES:
        location = locations[name]
        for short in shorts:
            user = users[_U[short]]
            if LocationFavorite.query.filter_by(location_id=location.id, user_id=user.id).first():
                result.skipped.append(f"omiljena {name} za {short}")
                continue
            db.session.add(LocationFavorite(location_id=location.id, user_id=user.id))
            result.created.append(f"omiljena {name} za {short}")


def _seed_comments(users: dict, locations: dict, result: SeedResult) -> None:
    now = _utc_now().replace(microsecond=0)
    for name, short, title, text, days_ago in DEMO_COMMENTS:
        location = locations[name]
        user = users[_U[short]]
        exists = LocationComment.query.filter_by(
            location_id=location.id, user_id=user.id, title=title
        ).first()
        if exists:
            result.skipped.append(f"komentar \"{title}\"")
            continue
        created_at = now - timedelta(days=days_ago)
        db.session.add(LocationComment(
            location_id=location.id, user_id=user.id, title=title, text=text,
            created_at=created_at, updated_at=created_at,
        ))
        result.created.append(f"komentar \"{title}\"")


# (lokacija, korisnik, vrsta, težina kg, dužina cm, pre koliko dana) – dnevnik ulova (deo B).
# Prva lokacija ima više ulova, da se vidi rekord; "Šljunkara" namerno nema nijedan.
DEMO_CATCHES = [
    ("Dunav kod Banatske Palanke", "nikola", "smuđ", 2.2, 61.0, 6),
    ("Dunav kod Banatske Palanke", "nikola", "šaran", 6.4, 72.5, 20),
    ("Dunav kod Banatske Palanke", "jelena", "som", 11.8, 118.0, 12),
    ("Srebrno jezero – plaža", "ana", "babuška", 0.4, 24.0, 3),
    ("Srebrno jezero – plaža", "milica", "šaran", 4.1, 61.0, 9),
    ("Tisa kod Titela", "stefan", "som", 18.4, 142.0, 2),
    ("Tisa kod Titela", "dragan", "štuka", 5.3, 81.5, 15),
    ("Kanal DTD kod Bačkog Jarka", "marko", "bandar", 1.1, 43.0, 7),
]


def _seed_catches(users: dict, locations: dict, result: SeedResult) -> None:
    today = date.today()
    for name, short, species, weight, length, days_ago in DEMO_CATCHES:
        location = locations[name]
        user = users[_U[short]]
        caught_on = today - timedelta(days=days_ago)
        # Bez datuma u proveri: datumi se računaju od danas, pa bi se sutra napravili duplikati.
        exists = Catch.query.filter_by(
            location_id=location.id, user_id=user.id, species=species, weight_kg=weight
        ).first()
        label = f"ulov {species} ({short}, {name})"
        if exists:
            result.skipped.append(label)
            continue
        db.session.add(Catch(
            location_id=location.id, user_id=user.id, species=species,
            weight_kg=weight, length_cm=length, caught_on=caught_on,
        ))
        result.created.append(label)
