"""Ocena lokacije (tabela `location_ratings`): jedan korisnik – jedna ocena po lokaciji."""
from sqlalchemy import func, select

from app.extensions import db
from app.models.location import Location
from app.models.user import _utc_now


class LocationRating(db.Model):
    __tablename__ = "location_ratings"
    __table_args__ = (
        # Korisnik ima najviše jednu ocenu po lokaciji; nova ocena menja staru.
        db.UniqueConstraint("location_id", "user_id", name="uq_location_ratings_user"),
        db.CheckConstraint("value BETWEEN 1 AND 5", name="ck_location_ratings_value"),
    )

    id = db.Column(db.Integer, primary_key=True)
    # Brisanje lokacije ili korisnika briše i ocene (CASCADE).
    location_id = db.Column(
        db.Integer, db.ForeignKey("locations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    value = db.Column(db.SmallInteger, nullable=False)  # 1–5
    created_at = db.Column(db.DateTime, nullable=False, default=_utc_now)
    updated_at = db.Column(db.DateTime, nullable=False, default=_utc_now, onupdate=_utc_now)

    location = db.relationship(
        "Location",
        backref=db.backref("ratings", cascade="all, delete-orphan", passive_deletes=True),
    )
    user = db.relationship(
        "User",
        backref=db.backref("location_ratings", cascade="all, delete-orphan", passive_deletes=True),
    )

    def __repr__(self) -> str:
        return f"<LocationRating {self.location_id} {self.user_id} {self.value}>"


# Prosek i broj ocena kao "kolone" lokacije: računa ih baza u istom upitu kojim se
# čitaju lokacije (podupit), pa lista lokacija ne pravi poseban upit za svaku lokaciju.
# Definišu se ovde jer moraju da znaju za LocationRating.
Location.average_rating = db.column_property(
    select(func.avg(LocationRating.value))
    .where(LocationRating.location_id == Location.id)
    .correlate_except(LocationRating)
    .scalar_subquery(),
    deferred=False,
)
Location.rating_count = db.column_property(
    select(func.count(LocationRating.id))
    .where(LocationRating.location_id == Location.id)
    .correlate_except(LocationRating)
    .scalar_subquery(),
    deferred=False,
)
