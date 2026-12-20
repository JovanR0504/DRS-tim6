"""Poslovna logika zahteva za ulogu autora: slanje, odobravanje, odbijanje."""
from app.extensions import db
from app.models import AuthorRequest, RequestStatus, Role, User
from app.models.user import _utc_now
from app.services import email_service
from app.sockets import notify_author_requests_changed


class PendingRequestExistsError(Exception):
    """Korisnik već ima zahtev koji čeka odluku."""


class RequestNotFoundError(Exception):
    """Zahtev sa tim ID-jem ne postoji."""


class AlreadyDecidedError(Exception):
    """Zahtev je već odobren ili odbijen."""


def submit(user: User) -> AuthorRequest:
    # Red korisnika se zaključava (SELECT ... FOR UPDATE), pa dva istovremena
    # zahteva istog korisnika idu jedan za drugim i drugi vidi prvi.
    db.session.get(User, user.id, with_for_update=True)
    pending = (
        AuthorRequest.query.filter_by(user_id=user.id, status=RequestStatus.PENDING)
        .with_for_update()
        .first()
    )
    if pending:
        db.session.rollback()  # otpušta zaključavanje
        raise PendingRequestExistsError()

    author_request = AuthorRequest(user_id=user.id)
    db.session.add(author_request)
    db.session.commit()
    # Posle commit-a, da admin pri ponovnom učitavanju liste zaista vidi promenu.
    notify_author_requests_changed()
    return author_request


def latest_for(user: User) -> AuthorRequest | None:
    return (
        AuthorRequest.query.filter_by(user_id=user.id)
        .order_by(AuthorRequest.id.desc())
        .first()
    )


def list_by_status(status: RequestStatus) -> list[AuthorRequest]:
    """Najstariji prvi, da admin redom rešava."""
    return AuthorRequest.query.filter_by(status=status).order_by(AuthorRequest.id).all()


def _lock_pending(request_id: int) -> AuthorRequest:
    """Zaključava zahtev, da dva admina ne mogu istovremeno da odluče o njemu."""
    author_request = db.session.get(AuthorRequest, request_id, with_for_update=True)
    if author_request is None:
        db.session.rollback()
        raise RequestNotFoundError()
    if author_request.status != RequestStatus.PENDING:
        db.session.rollback()
        raise AlreadyDecidedError()
    return author_request


def approve(request_id: int) -> AuthorRequest:
    author_request = _lock_pending(request_id)
    author_request.status = RequestStatus.APPROVED
    author_request.decided_at = _utc_now()
    # Uloga se čita iz baze pri svakom zahtevu, pa važi bez nove prijave.
    author_request.user.role = Role.AUTHOR
    db.session.commit()
    # Tek posle commit-a: ne javlja se odluka koja nije sačuvana.
    email_service.notify_author_decision(author_request)
    notify_author_requests_changed()  # i drugim adminima zahtev nestaje sa liste
    return author_request


def reject(request_id: int, reason: str) -> AuthorRequest:
    author_request = _lock_pending(request_id)
    author_request.status = RequestStatus.REJECTED
    author_request.rejection_reason = reason
    author_request.decided_at = _utc_now()
    db.session.commit()
    email_service.notify_author_decision(author_request)
    notify_author_requests_changed()  # i drugim adminima zahtev nestaje sa liste
    return author_request
