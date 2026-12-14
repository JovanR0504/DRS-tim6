"""Zaseban proces koji šalje imejlove iz reda u Redis-u.

Pokretanje: python -m app.workers.email_worker
(u Docker-u je to servis "email-worker").

Redis ključevi:
  email_queue      – poruke koje čekaju
  email_processing – poruka koja se upravo šalje; ako proces padne, ne gubi se
  email_failed     – poruke koje nisu poslate ni posle svih pokušaja (TTL 7 dana)

Predviđen je jedan worker proces.
"""
import json
import logging
import smtplib
import ssl
import time
from email.message import EmailMessage

import redis
from flask import current_app

from app import create_app
from app.extensions import get_redis
from app.services.email_service import QUEUE_KEY

PROCESSING_KEY = "email_processing"
FAILED_KEY = "email_failed"
FAILED_TTL_SECONDS = 7 * 24 * 60 * 60
MAX_ATTEMPTS = 3
RETRY_DELAY_SECONDS = 5

logger = logging.getLogger("email_worker")


def send(message: dict) -> None:
    """Šalje jednu poruku preko SMTP servera iz konfiguracije."""
    config = current_app.config
    email = EmailMessage()
    email["From"] = config["MAIL_FROM"]
    email["To"] = message["to"]
    email["Subject"] = message["subject"]
    email.set_content(message["body"])

    with smtplib.SMTP(config["MAIL_SERVER"], config["MAIL_PORT"], timeout=10) as smtp:
        if config["MAIL_USE_TLS"]:
            smtp.starttls(context=ssl.create_default_context())
        if config["MAIL_USERNAME"]:
            smtp.login(config["MAIL_USERNAME"], config["MAIL_PASSWORD"])
        smtp.send_message(email)


def _send_with_retries(raw: str) -> bool:
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            send(json.loads(raw))
            return True
        except Exception:
            # Hvata se sve: jedna loša poruka ne sme da ugasi ceo proces.
            logger.exception("Slanje nije uspelo (pokušaj %s od %s).", attempt, MAX_ATTEMPTS)
            if attempt < MAX_ATTEMPTS:
                time.sleep(RETRY_DELAY_SECONDS)
    return False


def process_next(timeout: int = 2) -> bool:
    """Čeka najviše `timeout` sekundi na poruku i šalje je. False ako je red prazan."""
    queue = get_redis()
    # Atomično premeštanje: poruka je uvek u nekoj od lista dok se ne pošalje.
    raw = queue.blmove(QUEUE_KEY, PROCESSING_KEY, timeout, src="RIGHT", dest="LEFT")
    if raw is None:
        return False

    if _send_with_retries(raw):
        logger.info("Imejl je poslat.")
    else:
        queue.lpush(FAILED_KEY, raw)
        queue.expire(FAILED_KEY, FAILED_TTL_SECONDS)
    queue.lrem(PROCESSING_KEY, 1, raw)
    return True


def recover_unfinished() -> None:
    """Vraća u red poruke koje su ostale nedovršene kada je proces prekinut."""
    queue = get_redis()
    while queue.lmove(PROCESSING_KEY, QUEUE_KEY, src="RIGHT", dest="RIGHT"):
        pass


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    with create_app().app_context():
        logger.info("Email worker čeka poruke.")
        recovered = False
        while True:
            try:
                if not recovered:
                    recover_unfinished()
                    recovered = True
                process_next()
            except redis.RedisError:
                logger.exception("Redis nije dostupan, pokušavam ponovo.")
                recovered = False
                time.sleep(RETRY_DELAY_SECONDS)


if __name__ == "__main__":
    main()
