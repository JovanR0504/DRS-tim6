"""Komentar na lokaciju (tabela `location_comments`)."""
from sqlalchemy import func, select

from app.extensions import db
from app.models.location import Location
from app.models.user import _utc_now


class LocationComment(db.Model):
    __tablename__ = "location_comments"

    id = db.Column(db.Integer, primary_key=True)
    # Brisanje lokacije ili korisnika briše i komentare (CASCADE).
    location_id = db.Column(
        db.Integer, db.ForeignKey("locations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title = db.Column(db.String(100), nullable=False)
    text = db.Column(db.Text, nullable=False)
    image = db.Column(db.String(255), nullable=True)  # opciona slika (sledeći korak)
    created_at = db.Column(db.DateTime, nullable=False, default=_utc_now)
    updated_at = db.Column(db.DateTime, nullable=False, default=_utc_now, onupdate=_utc_now)

    location = db.relationship(
        "Location",
        backref=db.backref("comments", cascade="all, delete-orphan", passive_deletes=True),
    )
    user = db.relationship(
        "User",
        backref=db.backref("location_comments", cascade="all, delete-orphan",
                           passive_deletes=True),
    )

    def __repr__(self) -> str:
        return f"<LocationComment {self.id} {self.title!r}>"


# Broj komentara lokacije – računa ga baza u istom upitu kojim se čitaju lokacije.
Location.comment_count = db.column_property(
    select(func.count(LocationComment.id))
    .where(LocationComment.location_id == Location.id)
    .correlate_except(LocationComment)
    .scalar_subquery(),
    deferred=False,
)
