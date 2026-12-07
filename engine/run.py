"""Pokretanje Engine servisa: `python run.py` (lokalno ili u Docker-u)."""
import os

from app import create_app
from app.extensions import socketio

app = create_app()

if __name__ == "__main__":
    # socketio.run pokreće i REST API i WebSocket na istom portu.
    socketio.run(
        app,
        host="0.0.0.0",
        port=int(os.environ.get("PORT", "5000")),
        debug=app.config["DEBUG"],
        allow_unsafe_werkzeug=True,  # razvojni server; dovoljan za projekat
    )
