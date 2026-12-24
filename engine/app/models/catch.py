"""Ulov iz dnevnika ulova (tabela `catches`)."""
from app.extensions import db
from app.models.location import Location  # noqa: F401  (tabela locations mora postojati u metapodacima)
from app.models.user import _utc_now


class Catch(db.Model):
    __tablename__ = "catches"
    # Druga linija odbrane: i baza odbija nemoguće vrednosti.
    __table_args__ = (
        db.CheckConstraint("weight_kg > 0", name="ck_catches_weight"),
        db.CheckConstraint("length_cm > 0", name="ck_catches_length"),
    )

    id = db.Column(db.Integer, primary_key=True)
    # Brisanje korisnika ili lokacije briše i ulove (CASCADE).
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    location_id = db.Column(
        db.Integer, db.ForeignKey("locations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    species = db.Column(db.String(60), nullable=False)  # vrsta ribe, npr. "som"
    # asdecimal=False: Python dobija float, koji se direktno šalje u JSON.
    weight_kg = db.Column(db.Numeric(6, 2, asdecimal=False), nullable=False)
    length_cm = db.Column(db.Numeric(5, 1, asdecimal=False), nullable=False)
    caught_on = db.Column(db.Date, nullable=False)  # datum ulova
    image = db.Column(db.String(255), nullable=True)  # putanja kao kod slike profila (opciono)
    created_at = db.Column(db.DateTime, nullable=False, default=_utc_now)

    user = db.relationship(
        "User",
        backref=db.backref("catches", cascade="all, delete-orphan", passive_deletes=True),
    )
    location = db.relationship(
        "Location",
        backref=db.backref("catches", cascade="all, delete-orphan", passive_deletes=True),
    )

    def __repr__(self) -> str:
        return f"<Catch {self.id} {self.species} {self.weight_kg}kg>"
