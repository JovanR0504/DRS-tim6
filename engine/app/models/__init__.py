"""SQLAlchemy modeli (tabele u bazi).

Svaki model ide u svoj fajl (npr. user.py, location.py) i uvozi se ovde,
da bi ga Flask-Migrate pronašao pri `flask db migrate`.
"""
from app.models.author_request import AuthorRequest, RequestStatus  # noqa: F401
from app.models.catch import Catch  # noqa: F401
from app.models.location import Difficulty, Location, LocationFish, WaterType  # noqa: F401
from app.models.location_comment import LocationComment  # noqa: F401
from app.models.location_favorite import LocationFavorite  # noqa: F401
from app.models.location_rating import LocationRating  # noqa: F401
from app.models.user import Gender, Role, User  # noqa: F401
