"""Poslovna logika komentara na lokacije."""
from app.extensions import db
from app.models import LocationComment, Role, User
from app.services.location_service import get_location


class CommentNotFoundError(Exception):
    """Komentar sa tim ID-jem ne postoji."""


class NotCommentOwnerError(Exception):
    """Korisnik menja ili briše tuđi komentar."""


def list_comments(location_id: int) -> list[LocationComment]:
    """Komentari lokacije, najnoviji prvi (404 ako lokacija ne postoji)."""
    get_location(location_id)
    return (
        LocationComment.query.filter_by(location_id=location_id)
        .order_by(LocationComment.created_at.desc(), LocationComment.id.desc())
        .all()
    )


def create_comment(location_id: int, user: User, data: dict) -> LocationComment:
    """Komentar sme da ostavi svaki prijavljen korisnik, i autor lokacije (specifikacija)."""
    location = get_location(location_id)
    comment = LocationComment(location=location, user=user, **data)
    db.session.add(comment)
    db.session.commit()
    return comment


def _get_comment(comment_id: int) -> LocationComment:
    comment = db.session.get(LocationComment, comment_id)
    if comment is None:
        raise CommentNotFoundError()
    return comment


def update_comment(comment_id: int, user: User, data: dict) -> LocationComment:
    """Komentar menja samo onaj ko ga je napisao."""
    comment = _get_comment(comment_id)
    if comment.user_id != user.id:
        raise NotCommentOwnerError()
    for field, value in data.items():
        setattr(comment, field, value)
    db.session.commit()
    return comment


def delete_comment(comment_id: int, user: User) -> None:
    """Briše onaj ko je napisao komentar, ili admin (uklanjanje neprimerenih komentara)."""
    comment = _get_comment(comment_id)
    if comment.user_id != user.id and user.role != Role.ADMIN:
        raise NotCommentOwnerError()
    db.session.delete(comment)
    db.session.commit()
