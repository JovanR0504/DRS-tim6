"""Testovi modela User koji ne zahtevaju bazu."""
from app.models import Gender, Role, User


def test_password_is_stored_as_hash(app):
    user = User()
    user.set_password("tajna123")

    assert user.password_hash != "tajna123"
    assert user.password_hash.startswith("scrypt:")


def test_check_password_accepts_correct_and_rejects_wrong(app):
    user = User()
    user.set_password("tajna123")

    assert user.check_password("tajna123") is True
    assert user.check_password("tajna124") is False
    assert user.check_password("") is False


def test_check_password_without_hash_returns_false(app):
    assert User().check_password("bilo-sta") is False


def test_same_password_gives_different_hashes(app):
    # So (salt) je nasumičan, pa ista lozinka ne daje isti heš.
    first, second = User(), User()
    first.set_password("tajna123")
    second.set_password("tajna123")

    assert first.password_hash != second.password_hash


def test_email_is_normalized(app):
    user = User(email="  Pera.Peric@Example.COM ")

    assert user.email == "pera.peric@example.com"


def test_enum_values_match_database_values():
    assert [r.value for r in Role] == ["fisherman", "author", "admin"]
    assert [g.value for g in Gender] == ["male", "female", "other"]
