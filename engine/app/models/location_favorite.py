"""Omiljena lokacija korisnika (tabela `location_favorites`)."""
from sqlalchemy import func, select

from app.extensions import db
from app.models.location import Location
from app.models.user import _utc_now


class LocationFavorite(db.Model):
    __tablename__ = "location_favorites"
    # Lokacija je u omiljenim jednog korisnika najviše jednom.
    __table_args__ = (
        db.UniqueConstraint("location_id", "user_id", name="uq_location_favorites_user"),
    )

    id = db.Column(db.Integer, primary_key=True)
    # Brisanje lokacije ili korisnika briše i oznake "omiljena" (CASCADE).
    location_id = db.Column(
        db.Integer, db.ForeignKey("locations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    created_at = db.Column(db.DateTime, nullable=False, default=_utc_now)  # kada je dodata

    location = db.relationship(
        "Location",
        backref=db.backref("favorites", cascade="all, delete-orphan", passive_deletes=True),
    )
    user = db.relationship(
        "User",
        backref=db.backref("location_favorites", cascade="all, delete-orphan",
                           passive_deletes=True),
    )

    def __repr__(self) -> str:
        return f"<LocationFavorite {self.location_id} {self.user_id}>"


# Broj korisnika kojima je lokacija omiljena – računa ga baza u istom upitu kojim
# se čitaju lokacije (isto kao prosek ocena u location_rating.py).
Location.favorite_count = db.column_property(
    select(func.count(LocationFavorite.id))
    .where(LocationFavorite.location_id == Location.id)
    .correlate_except(LocationFavorite)
    .scalar_subquery(),
    deferred=False,
)
