"""Ribolovna lokacija (tabela `locations`) i njene ciljne ribe (tabela `location_fish`)."""
import enum
import unicodedata

from app.extensions import db
from app.models.user import _enum_values, _utc_now


def _fish_key(name: str) -> str:
    """Naziv ribe bez kvačica i velikih slova: "Šaran" → "saran", "smuđ" → "smud".

    Tako i MySQL poredi nazive (kolacija utf8mb4_0900_ai_ci), pa Python i baza
    isto odlučuju da li su dva naziva ista riba.
    """
    # NFD razdvaja slovo i kvačicu (š → s + ˇ); "Mn" su same kvačice, njih izbacujemo.
    letters = unicodedata.normalize("NFD", name.casefold())
    without_marks = "".join(c for c in letters if unicodedata.category(c) != "Mn")
    return without_marks.replace("đ", "d")  # đ je posebno slovo, NFD ga ne razdvaja


class WaterType(str, enum.Enum):
    RIVER = "river"  # reka
    LAKE = "lake"  # jezero
    CANAL = "canal"  # kanal
    SEA = "sea"  # more
    GRAVEL_PIT = "gravel_pit"  # šljunčara
    OTHER = "other"  # ostalo (npr. ribnjak, bara)


class Difficulty(str, enum.Enum):
    BEGINNER = "beginner"  # početnik
    INTERMEDIATE = "intermediate"  # srednji
    ADVANCED = "advanced"  # napredni


class Location(db.Model):
    __tablename__ = "locations"
    # Druga linija odbrane: i baza odbija nemoguće vrednosti, čak i ako
    # neko zaobiđe validaciju u šemi (npr. direktnim upisom u bazu).
    __table_args__ = (
        db.CheckConstraint("latitude BETWEEN -90 AND 90", name="ck_locations_latitude"),
        db.CheckConstraint("longitude BETWEEN -180 AND 180", name="ck_locations_longitude"),
        db.CheckConstraint("recommended_anglers >= 1", name="ck_locations_recommended_anglers"),
    )

    id = db.Column(db.Integer, primary_key=True)
    # Dogovor sa B: kada se obriše autor, baza briše i sve njegove lokacije
    # (a preko njih i ribe, ocene, omiljene i komentare na tim lokacijama).
    author_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name = db.Column(db.String(120), nullable=False)
    # 6 decimala ≈ 0,1 m tačnosti, dovoljno za prognozu i mapu.
    # asdecimal=False: Python dobija float, koji se direktno šalje u JSON.
    latitude = db.Column(db.Numeric(8, 6, asdecimal=False), nullable=False)
    longitude = db.Column(db.Numeric(9, 6, asdecimal=False), nullable=False)
    water_type = db.Column(
        db.Enum(WaterType, name="location_water_type", values_callable=_enum_values),
        nullable=False,
    )
    season = db.Column(db.String(100), nullable=False)  # npr. "proleće i jesen"
    time_of_day = db.Column(db.String(100), nullable=False)  # npr. "rano jutro"
    trip_duration = db.Column(db.String(50), nullable=False)  # npr. "pola dana"
    difficulty = db.Column(
        db.Enum(Difficulty, name="location_difficulty", values_callable=_enum_values),
        nullable=False,
    )
    recommended_anglers = db.Column(db.Integer, nullable=False)
    equipment = db.Column(db.Text, nullable=False)  # oprema i mamci
    technique = db.Column(db.Text, nullable=False)  # koraci / tehnika ribolova
    image = db.Column(db.String(255), nullable=True)  # putanja kao kod slike profila

    # Dodatne oznake
    night_fishing = db.Column(db.Boolean, nullable=False, default=False)
    free = db.Column(db.Boolean, nullable=False, default=False)
    kid_friendly = db.Column(db.Boolean, nullable=False, default=False)
    permit_required = db.Column(db.Boolean, nullable=False, default=False)

    created_at = db.Column(db.DateTime, nullable=False, default=_utc_now)
    updated_at = db.Column(db.DateTime, nullable=False, default=_utc_now, onupdate=_utc_now)

    # passive_deletes: pri brisanju korisnika ORM ne učitava lokacije, nego
    # ih briše baza (ON DELETE CASCADE) – isto kao kod zahteva za autora.
    author = db.relationship(
        "User",
        backref=db.backref("locations", cascade="all, delete-orphan", passive_deletes=True),
    )
    # Ribe su deo lokacije: dodaju se i brišu zajedno sa njom.
    fish = db.relationship(
        "LocationFish",
        back_populates="location",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="LocationFish.id",
    )

    @property
    def fish_species(self) -> list[str]:
        """Nazivi ciljnih riba, redom kojim su uneti."""
        return [f.species for f in self.fish]

    @fish_species.setter
    def fish_species(self, names: list[str]) -> None:
        """Zamenjuje listu ciljnih riba (koristi se pri dodavanju i izmeni).

        Riba koja ostaje zadržava svoj red u bazi. Kada bi se pravio nov red, SQLAlchemy
        bi upisao novi pre brisanja starog i prekršio unique (location_id, species).
        """
        existing = {_fish_key(f.species): f for f in self.fish}
        new_fish = []
        for name in names:
            fish = existing.pop(_fish_key(name), None) or LocationFish()
            fish.species = name  # mogu se promeniti veličina slova i kvačice
            new_fish.append(fish)
        self.fish = new_fish

    def __repr__(self) -> str:
        return f"<Location {self.id} {self.name!r}>"


class LocationFish(db.Model):
    """Jedna ciljna riba jedne lokacije. Posebna tabela jer lokacija ima 1 ili više riba."""

    __tablename__ = "location_fish"
    # Ista riba se ne ponavlja na istoj lokaciji.
    __table_args__ = (
        db.UniqueConstraint("location_id", "species", name="uq_location_fish_species"),
    )

    id = db.Column(db.Integer, primary_key=True)
    location_id = db.Column(
        db.Integer, db.ForeignKey("locations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    species = db.Column(db.String(60), nullable=False, index=True)  # npr. "šaran"

    location = db.relationship("Location", back_populates="fish")

    def __repr__(self) -> str:
        return f"<LocationFish {self.location_id} {self.species!r}>"
