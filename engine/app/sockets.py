"""WebSocket (Flask-SocketIO): ko sme da se poveže i kome stižu obaveštenja.

Klijent se povezuje sa io(URL, { auth: { token } }) – isti JWT kao za REST.
Admini ulaze u sobu "admins". Soba je grupa veza kojoj se poruka šalje odjednom.

Obaveštenje ne nosi podatke, nego samo kaže da se lista promenila. Klijent je zatim
ponovo učita preko REST-a, gde se token i uloga proveravaju pri svakom zahtevu.
"""
from flask_socketio import ConnectionRefusedError, join_room

from app.extensions import socketio
from app.models import Role
from app.security import get_user_from_token

ADMIN_ROOM = "admins"
AUTHOR_REQUESTS_CHANGED = "author_requests_changed"


@socketio.on("connect")
def _connect(auth=None):
    token = auth.get("token") if isinstance(auth, dict) else None
    user = get_user_from_token(token)
    if user is None:
        raise ConnectionRefusedError("Niste prijavljeni.")
    if user.role == Role.ADMIN:
        join_room(ADMIN_ROOM)


def notify_author_requests_changed() -> None:
    """Javlja povezanim adminima da je zahtev poslat ili rešen. Zvati posle commit-a."""
    socketio.emit(AUTHOR_REQUESTS_CHANGED, to=ADMIN_ROOM)
