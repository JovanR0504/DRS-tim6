"""Zaseban proces koji šalje imejlove iz reda u Redis-u, preko multiprocessing.Pool.

Pokretanje: python -m app.workers.email_worker
(u Docker-u je to servis "email-worker").

Podela posla:
  glavni proces  – uzima poruke iz Redis reda i vodi evidenciju (šta se šalje, šta je gotovo)
  procesi iz Pool-a – samo šalju imejl preko SMTP-a (to je sporo, pa se radi paralelno)

Redis ključevi:
  email_queue      – poruke koje čekaju
  email_processing – poruke koje se upravo šalju; ako proces padne, ne gube se
  email_failed     – poruke koje nisu poslate ni posle svih pokušaja (TTL 7 dana)

Predviđen je jedan email-worker kontejner (jedan glavni proces sa više procesa u Pool-u).
"""
import json
import logging
import multiprocessing
import os
import signal
import smtplib
import ssl
import sys
import time
from email.message import EmailMessage

import redis

from app import create_app
from app.extensions import get_redis
from app.services.email_service import QUEUE_KEY

PROCESSING_KEY = "email_processing"
FAILED_KEY = "email_failed"
FAILED_TTL_SECONDS = 7 * 24 * 60 * 60
MAX_ATTEMPTS = 3
RETRY_DELAY_SECONDS = 5
WORKER_PROCESSES = 2  # koliko imejlova se šalje istovremeno

logger = logging.getLogger("email_worker")


# ------------------------------------------------ posao procesa iz Pool-a
# Ove funkcije rade u detetu: ne smeju da koriste Flask ni Redis, zato dobijaju
# sve što im treba kao običan rečnik (settings), koji se bez problema prenosi.

def mail_settings(config) -> dict:
    """Podešavanja SMTP servera iz Flask konfiguracije."""
    return {
        "server": config["MAIL_SERVER"],
        "port": config["MAIL_PORT"],
        "use_tls": config["MAIL_USE_TLS"],
        "username": config["MAIL_USERNAME"],
        "password": config["MAIL_PASSWORD"],
        "sender": config["MAIL_FROM"],
    }


def send(message: dict, settings: dict) -> None:
    """Šalje jednu poruku preko SMTP servera."""
    email = EmailMessage()
    email["From"] = settings["sender"]
    email["To"] = message["to"]
    email["Subject"] = message["subject"]
    email.set_content(message["body"])

    with smtplib.SMTP(settings["server"], settings["port"], timeout=10) as smtp:
        if settings["use_tls"]:
            smtp.starttls(context=ssl.create_default_context())
        if settings["username"]:
            smtp.login(settings["username"], settings["password"])
        smtp.send_message(email)


def send_with_retries(raw: str, settings: dict) -> bool:
    """Šalje poruku do MAX_ATTEMPTS puta. Vraća True ako je poslata."""
    try:
        message = json.loads(raw)
    except ValueError:
        logger.error("Poruka u redu nije ispravan JSON, preskačem.")
        return False  # ponovni pokušaj ne bi ništa promenio

    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            send(message, settings)
            logger.info("Imejl je poslat (proces %s).", os.getpid())
            return True
        except Exception:
            # Hvata se sve: jedna loša poruka ne sme da obori proces iz Pool-a.
            logger.exception("Slanje nije uspelo (pokušaj %s od %s).", attempt, MAX_ATTEMPTS)
            if attempt < MAX_ATTEMPTS:
                time.sleep(RETRY_DELAY_SECONDS)
    return False


# ------------------------------------------------------- glavni proces (Redis)

def take_next(timeout: float) -> str | None:
    """Čeka najviše `timeout` sekundi na poruku. Vraća None ako je red prazan."""
    # Atomično premeštanje: poruka je uvek u nekoj od lista dok se ne pošalje.
    return get_redis().blmove(QUEUE_KEY, PROCESSING_KEY, timeout, src="RIGHT", dest="LEFT")


def finish(raw: str, sent: bool) -> None:
    """Zatvara poruku: neposlata ide u email_failed, a iz email_processing se briše."""
    queue = get_redis()
    if not sent:
        queue.lpush(FAILED_KEY, raw)
        queue.expire(FAILED_KEY, FAILED_TTL_SECONDS)
    queue.lrem(PROCESSING_KEY, 1, raw)


def recover_unfinished() -> None:
    """Vraća u red poruke koje su ostale nedovršene kada je proces prekinut."""
    queue = get_redis()
    while queue.lmove(PROCESSING_KEY, QUEUE_KEY, src="RIGHT", dest="RIGHT"):
        pass


def step(pool, in_flight: list, settings: dict, timeout: float = 1) -> list:
    """Jedan krug rada glavnog procesa. in_flight je lista (poruka, rezultat).

    1. zatvara poruke čije je slanje završeno,
    2. ako ima slobodnog procesa u Pool-u, uzima sledeću poruku i šalje je detetu.
    Vraća novu listu poruka koje se još šalju.
    """
    still_sending = []
    for raw, result in in_flight:
        if not result.ready():
            still_sending.append((raw, result))
            continue
        try:
            sent = result.get()
        except Exception:
            logger.exception("Proces za slanje je pao.")
            sent = False
        finish(raw, sent)

    if len(still_sending) < WORKER_PROCESSES:
        # Dok se nešto šalje, kratko čekanje, da se gotove poruke brzo zatvore.
        raw = take_next(0.2 if still_sending else timeout)
        if raw is not None:
            still_sending.append((raw, pool.apply_async(send_with_retries, (raw, settings))))
    else:
        time.sleep(0.1)  # svi procesi su zauzeti
    return still_sending


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    # Na "docker compose down" stiže SIGTERM; sa exit se Pool uredno gasi.
    signal.signal(signal.SIGTERM, lambda signum, frame: sys.exit(0))

    app = create_app()
    with app.app_context():
        settings = mail_settings(app.config)
        # Samo pri pokretanju: tada ništa nije u slanju, pa je sve u email_processing zaostalo.
        recover_unfinished()
        with multiprocessing.Pool(processes=WORKER_PROCESSES) as pool:
            logger.info("Email worker čeka poruke (%s procesa za slanje).", WORKER_PROCESSES)
            in_flight: list = []
            while True:
                try:
                    in_flight = step(pool, in_flight, settings)
                except redis.RedisError:
                    logger.exception("Redis nije dostupan, pokušavam ponovo.")
                    time.sleep(RETRY_DELAY_SECONDS)


if __name__ == "__main__":
    main()
