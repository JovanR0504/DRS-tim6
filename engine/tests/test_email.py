"""Testovi za red imejlova i worker proces (bez pravog SMTP servera)."""
import json
import multiprocessing
import os

import pytest
import redis

from app.extensions import get_redis
from app.models import Role
from app.services import email_service
from app.workers import email_worker

QUEUE = email_service.QUEUE_KEY
PROCESSING = email_worker.PROCESSING_KEY
FAILED = email_worker.FAILED_KEY


class FakeSMTP:
    """Zamena za smtplib.SMTP koja pamti šta bi poslala."""

    def __init__(self):
        self.sent = []
        self.calls = []
        self.failures = 0  # koliko sledećih slanja treba da pukne

    def __call__(self, server, port, timeout):
        self.calls.append(("connect", server, port))
        return self

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def starttls(self, context):
        self.calls.append(("starttls",))

    def login(self, username, password):
        self.calls.append(("login", username, password))

    def send_message(self, message):
        if self.failures:
            self.failures -= 1
            raise ConnectionError("SMTP ne radi")
        self.sent.append(message)


class PidRecordingSMTP(FakeSMTP):
    """Upisuje broj procesa koji šalje, jer se u detetu ne vidi lista `sent`."""

    def __init__(self, path):
        super().__init__()
        self.path = path

    def send_message(self, message):
        with open(self.path, "a") as file:
            file.write(f"{os.getpid()}\n")


@pytest.fixture
def smtp(monkeypatch):
    fake = FakeSMTP()
    monkeypatch.setattr(email_worker.smtplib, "SMTP", fake)
    monkeypatch.setattr(email_worker.time, "sleep", lambda seconds: None)
    return fake


@pytest.fixture
def settings(db_app):
    return email_worker.mail_settings(db_app.config)


MESSAGE = {"to": "pera@example.com", "subject": "Naslov č", "body": "Tekst šđ"}


def queued():
    return [json.loads(raw) for raw in get_redis().lrange(QUEUE, 0, -1)]


def decide(client, make_user, auth_header, action, body=None):
    """Ribolovac šalje zahtev, admin odlučuje. Vraća (ribolovac, odgovor)."""
    user = make_user()
    admin = make_user(role=Role.ADMIN)
    sent = client.post("/api/author-requests", headers=auth_header(user))
    request_id = sent.get_json()["request"]["id"]
    response = client.post(
        f"/api/admin/author-requests/{request_id}/{action}",
        json=body,
        headers=auth_header(admin),
    )
    return user, response


# ------------------------------------------------------- ubacivanje u red

def test_approval_queues_email(db_client, make_user, auth_header):
    user, response = decide(db_client, make_user, auth_header, "approve")

    assert response.status_code == 200
    [message] = queued()
    assert message["to"] == user.email
    assert "odobren" in message["subject"]


def test_rejection_email_contains_reason(db_client, make_user, auth_header):
    decide(db_client, make_user, auth_header, "reject", {"reason": "Premalo podataka."})

    [message] = queued()
    assert "odbijen" in message["subject"]
    assert "Premalo podataka." in message["body"]


def test_decision_succeeds_when_queue_is_down(
    db_client, make_user, auth_header, monkeypatch
):
    class BrokenRedis:
        def lpush(self, *args):
            raise redis.ConnectionError("Redis ne radi")

    monkeypatch.setattr(email_service, "get_redis", lambda: BrokenRedis())

    _, response = decide(db_client, make_user, auth_header, "approve")

    assert response.status_code == 200
    assert response.get_json()["request"]["status"] == "approved"


# ------------------------------------------- slanje (posao procesa iz Pool-a)

def test_send_builds_email(smtp, settings):
    email_worker.send(MESSAGE, settings)

    [message] = smtp.sent
    assert message["To"] == "pera@example.com"
    assert message["Subject"] == "Naslov č"
    assert "Tekst šđ" in message.get_content()


def test_tls_and_login_when_configured(smtp, settings):
    settings = {**settings, "use_tls": True, "username": "korisnik", "password": "tajna"}

    email_worker.send(MESSAGE, settings)

    assert ("starttls",) in smtp.calls
    assert ("login", "korisnik", "tajna") in smtp.calls


def test_no_tls_or_login_by_default(smtp, settings):
    email_worker.send(MESSAGE, settings)

    assert ("starttls",) not in smtp.calls
    assert not [call for call in smtp.calls if call[0] == "login"]


def test_retries_after_failure(smtp, settings):
    smtp.failures = 2

    assert email_worker.send_with_retries(json.dumps(MESSAGE), settings) is True
    assert len(smtp.sent) == 1


def test_gives_up_after_three_attempts(smtp, settings):
    smtp.failures = 3

    assert email_worker.send_with_retries(json.dumps(MESSAGE), settings) is False
    assert smtp.sent == []


def test_bad_json_is_not_retried(smtp, settings):
    assert email_worker.send_with_retries("nije json", settings) is False
    assert smtp.calls == []


def test_message_with_missing_field_fails(smtp, settings):
    assert email_worker.send_with_retries(json.dumps({"to": "a@b.com"}), settings) is False


# ------------------------------------------- glavni proces (Redis evidencija)

def test_take_next_returns_oldest_and_marks_it_processing(db_app):
    email_service.enqueue("prvi@example.com", "1", "a")
    email_service.enqueue("drugi@example.com", "2", "b")

    raw = email_worker.take_next(timeout=1)

    assert json.loads(raw)["to"] == "prvi@example.com"
    assert get_redis().llen(QUEUE) == 1
    assert get_redis().lrange(PROCESSING, 0, -1) == [raw]


def test_take_next_with_empty_queue(db_app):
    assert email_worker.take_next(timeout=1) is None


def test_finish_sent_removes_from_processing(db_app):
    email_service.enqueue("a@b.com", "s", "b")
    raw = email_worker.take_next(timeout=1)

    email_worker.finish(raw, sent=True)

    assert get_redis().llen(PROCESSING) == 0
    assert get_redis().llen(FAILED) == 0


def test_finish_unsent_goes_to_failed_with_ttl(db_app):
    email_service.enqueue("a@b.com", "s", "b")
    raw = email_worker.take_next(timeout=1)

    email_worker.finish(raw, sent=False)

    assert get_redis().llen(PROCESSING) == 0
    assert get_redis().lrange(FAILED, 0, -1) == [raw]
    assert get_redis().ttl(FAILED) > 0


def test_unfinished_email_is_recovered(db_app):
    get_redis().lpush(PROCESSING, json.dumps(MESSAGE))

    email_worker.recover_unfinished()

    assert queued() == [MESSAGE]
    assert get_redis().llen(PROCESSING) == 0


# ------------------------------------------------- stvarni multiprocessing

def run_until_idle(pool, settings):
    """Vrti glavni proces dok se red ne isprazni i sve poruke ne budu poslate."""
    in_flight = []
    for _ in range(200):
        in_flight = email_worker.step(pool, in_flight, settings)
        if not in_flight and get_redis().llen(QUEUE) == 0:
            return
    raise AssertionError("Worker nije završio sve poruke.")


@pytest.mark.skipif(
    multiprocessing.get_start_method() != "fork",
    reason="Test zamenjuje SMTP u detetu, što radi samo kada se proces pravi sa fork (Linux/Docker).",
)
def test_emails_are_sent_by_other_processes(db_app, settings, monkeypatch, tmp_path):
    pids_file = tmp_path / "pids.txt"
    monkeypatch.setattr(email_worker.smtplib, "SMTP", PidRecordingSMTP(pids_file))
    for number in range(4):
        email_service.enqueue(f"korisnik{number}@example.com", "s", "b")

    # Pool se pravi posle zamene SMTP-a, da je deca naslede.
    with multiprocessing.Pool(processes=email_worker.WORKER_PROCESSES) as pool:
        run_until_idle(pool, settings)

    pids = [int(line) for line in pids_file.read_text().split()]
    assert len(pids) == 4
    assert os.getpid() not in pids  # nije slao glavni proces
    assert get_redis().llen(PROCESSING) == 0
    assert get_redis().llen(FAILED) == 0


@pytest.mark.skipif(
    multiprocessing.get_start_method() != "fork",
    reason="Test zamenjuje SMTP u detetu, što radi samo kada se proces pravi sa fork (Linux/Docker).",
)
def test_failed_email_ends_in_failed_list(db_app, settings, monkeypatch):
    class AlwaysFailing(FakeSMTP):
        def send_message(self, message):
            raise ConnectionError("SMTP ne radi")

    monkeypatch.setattr(email_worker.smtplib, "SMTP", AlwaysFailing())
    monkeypatch.setattr(email_worker.time, "sleep", lambda seconds: None)
    email_service.enqueue("a@b.com", "s", "b")

    with multiprocessing.Pool(processes=1) as pool:
        run_until_idle(pool, settings)

    assert get_redis().llen(FAILED) == 1
    assert get_redis().llen(PROCESSING) == 0
