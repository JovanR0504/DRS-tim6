# Slanje imejla

Engine ne šalje imejl u toku HTTP zahteva. Upiše poruku u Redis listu `email_queue`,
a šalje je zaseban proces (servis `email-worker`).

## Kako poslati imejl iz drugog dela (npr. komentari)
```python
from app.services import email_service

# posle db.session.commit()
email_service.enqueue(author.email, "Nov komentar", "Tekst poruke")
```

## Server
- **Razvoj:** Mailpit iz `docker-compose.yml`. Ništa ne ide napolje; poruke su na http://localhost:8025.
- **Pravo slanje:** postavi `MAIL_*` u `.env` (vidi `.env.example`), pa `docker compose up -d`.

## Greške
- Slanje se pokušava 3 puta; neuspele poruke su u listi `email_failed` 7 dana.
- Poruka koja se šalje stoji u `email_processing`, pa se posle pada procesa šalje ponovo
  (u retkom slučaju može stići dva puta).
- Predviđen je jedan worker proces.

Log: `docker compose logs -f email-worker`
