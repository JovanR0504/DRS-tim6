"""Testovi za red imejlova i worker proces (bez pravog SMTP servera)."""
import json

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


@pytest.fixture
def smtp(monkeypatch):
    fake = FakeSMTP()
    monkeypatch.setattr(email_worker.smtplib, "SMTP", fake)
    monkeypatch.setattr(email_worker.time, "sleep", lambda seconds: None)
    return fake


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


# ------------------------------------------------------------------ worker

def test_worker_sends_queued_email(db_app, smtp):
    email_service.enqueue("pera@example.com", "Naslov č", "Tekst šđ")

    assert email_worker.process_next(timeout=1) is True

    [message] = smtp.sent
    assert message["To"] == "pera@example.com"
    assert message["Subject"] == "Naslov č"
    assert "Tekst šđ" in message.get_content()
    assert get_redis().llen(QUEUE) == 0
    assert get_redis().llen(PROCESSING) == 0


def test_worker_sends_oldest_first(db_app, smtp):
    email_service.enqueue("prvi@example.com", "1", "a")
    email_service.enqueue("drugi@example.com", "2", "b")

    email_worker.process_next(timeout=1)

    assert smtp.sent[0]["To"] == "prvi@example.com"


def test_worker_with_empty_queue(db_app, smtp):
    assert email_worker.process_next(timeout=1) is False
    assert smtp.sent == []


def test_worker_retries_after_failure(db_app, smtp):
    smtp.failures = 2
    email_service.enqueue("pera@example.com", "s", "b")

    email_worker.process_next(timeout=1)

    assert len(smtp.sent) == 1
    assert get_redis().llen(FAILED) == 0


def test_worker_gives_up_after_three_attempts(db_app, smtp):
    smtp.failures = 3
    email_service.enqueue("pera@example.com", "s", "b")

    email_worker.process_next(timeout=1)

    assert smtp.sent == []
    assert get_redis().llen(FAILED) == 1
    assert get_redis().ttl(FAILED) > 0
    assert get_redis().llen(PROCESSING) == 0


def test_bad_message_does_not_stop_worker(db_app, smtp):
    get_redis().lpush(QUEUE, "nije json")

    assert email_worker.process_next(timeout=1) is True
    assert get_redis().llen(FAILED) == 1


def test_unfinished_email_is_recovered(db_app, smtp):
    get_redis().lpush(PROCESSING, json.dumps({"to": "a@b.com", "subject": "s", "body": "b"}))

    email_worker.recover_unfinished()
    email_worker.process_next(timeout=1)

    assert smtp.sent[0]["To"] == "a@b.com"
    assert get_redis().llen(PROCESSING) == 0


def test_tls_and_login_when_configured(db_app, smtp, monkeypatch):
    for key, value in {
        "MAIL_USE_TLS": True,
        "MAIL_USERNAME": "korisnik",
        "MAIL_PASSWORD": "tajna",
    }.items():
        monkeypatch.setitem(db_app.config, key, value)

    email_worker.send({"to": "a@b.com", "subject": "s", "body": "b"})

    assert ("starttls",) in smtp.calls
    assert ("login", "korisnik", "tajna") in smtp.calls
