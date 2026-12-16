"""Priprema imejlova i njihovo ubacivanje u red u Redis-u.

Engine ne šalje imejl sam: upiše poruku u red i odmah odgovori na HTTP zahtev,
a šalje je zaseban proces (app/workers/email_worker.py).

Redis ključ: email_queue – lista poruka koje čekaju (nema TTL, da se ne izgube).
"""
import json
import logging

import redis

from app.extensions import get_redis
from app.models import AuthorRequest, RequestStatus

QUEUE_KEY = "email_queue"

logger = logging.getLogger(__name__)


def enqueue(to: str, subject: str, body: str) -> None:
    """Dodaje poruku u red. Ako Redis ne radi, samo beleži grešku u log."""
    message = json.dumps({"to": to, "subject": subject, "body": body})
    try:
        get_redis().lpush(QUEUE_KEY, message)
    except redis.RedisError:
        # Odluka je već sačuvana u bazi; zbog imejla zahtev ne sme da pukne.
        logger.exception("Imejl za %s nije dodat u red.", to)


def notify_author_decision(author_request: AuthorRequest) -> None:
    """Javlja korisniku da li je zahtev za ulogu autora odobren ili odbijen."""
    user = author_request.user
    if author_request.status == RequestStatus.APPROVED:
        subject = "Zahtev za ulogu autora je odobren"
        text = "Vaš zahtev je odobren. Od sada možete da objavljujete ribolovne lokacije."
    else:
        subject = "Zahtev za ulogu autora je odbijen"
        text = (
            "Vaš zahtev je odbijen.\n\n"
            f"Razlog: {author_request.rejection_reason}\n\n"
            "Možete poslati nov zahtev."
        )
    enqueue(user.email, subject, f"Zdravo {user.first_name},\n\n{text}\n")
