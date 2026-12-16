"""Zahtev ribolovca za ulogu autora (tabela `author_requests`)."""
import enum

from app.extensions import db
from app.models.user import _enum_values, _utc_now


class RequestStatus(str, enum.Enum):
    PENDING = "pending"  # čeka odluku admina
    APPROVED = "approved"
    REJECTED = "rejected"


class AuthorRequest(db.Model):
    __tablename__ = "author_requests"

    id = db.Column(db.Integer, primary_key=True)
    # Kada se obriše korisnik, baza briše i njegove zahteve.
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    status = db.Column(
        db.Enum(RequestStatus, name="author_request_status", values_callable=_enum_values),
        nullable=False,
        default=RequestStatus.PENDING,
        index=True,
    )
    rejection_reason = db.Column(db.String(500), nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=_utc_now)
    decided_at = db.Column(db.DateTime, nullable=True)

    user = db.relationship(
        "User",
        backref=db.backref("author_requests", cascade="all, delete-orphan", passive_deletes=True),
    )
