"""Model korisnika platforme (tabela `users`)."""
import enum
from datetime import datetime, timezone

from sqlalchemy.orm import validates
from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db


class Role(str, enum.Enum):
    """Uloge korisnika. Nov korisnik je uvek ribolovac."""

    FISHERMAN = "fisherman"  # ribolovac (čitalac)
    AUTHOR = "author"  # sme da objavljuje lokacije
    ADMIN = "admin"


class Gender(str, enum.Enum):
    MALE = "male"
    FEMALE = "female"
    OTHER = "other"


def _enum_values(enum_class):
    # U bazi se čuva vrednost ("fisherman"), a ne ime člana ("FISHERMAN").
    return [member.value for member in enum_class]


def _utc_now():
    # MySQL DATETIME ne čuva vremensku zonu; dogovor: sva vremena su u UTC-u.
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    first_name = db.Column(db.String(50), nullable=False)
    last_name = db.Column(db.String(50), nullable=False)
    email = db.Column(db.String(120), nullable=False, unique=True, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    date_of_birth = db.Column(db.Date, nullable=False)
    gender = db.Column(
        db.Enum(Gender, name="user_gender", values_callable=_enum_values),
        nullable=False,
    )
    country = db.Column(db.String(60), nullable=False)
    street = db.Column(db.String(100), nullable=False)
    street_number = db.Column(db.String(10), nullable=False)
    role = db.Column(
        db.Enum(Role, name="user_role", values_callable=_enum_values),
        nullable=False,
        default=Role.FISHERMAN,
    )
    profile_image = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=_utc_now)

    @validates("email")
    def _normalize_email(self, key, value):
        """Email se uvek čuva bez razmaka i malim slovima."""
        return value.strip().lower() if value else value

    def set_password(self, password: str) -> None:
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        if not self.password_hash:
            return False
        return check_password_hash(self.password_hash, password)

    def __repr__(self) -> str:
        return f"<User {self.id} {self.email} {self.role.value if self.role else None}>"
