# Slanje imejla

Engine ne šalje imejl u toku HTTP zahteva. Upiše poruku u Redis listu `email_queue`,
a šalje je zaseban proces (servis `email-worker`) pomoću biblioteke **`multiprocessing`**.

```
Engine → Redis lista email_queue → email-worker (glavni proces) → multiprocessing.Pool (2 procesa) → SMTP
```

- **Glavni proces** workera uzima poruke iz reda i vodi evidenciju; **procesi iz Pool-a** samo šalju (SMTP je
  sporo), pa se `WORKER_PROCESSES` imejlova šalje istovremeno (`app/workers/email_worker.py`).
- Redis red je dodatak: čuva poruke dok worker ne stigne ili ne radi, a slanje obavlja `multiprocessing`.

## Kako poslati imejl iz drugog dela (npr. komentari)
```python
from app.services import email_service

# posle db.session.commit()
email_service.enqueue(author.email, "Nov komentar", "Tekst poruke")
```

## Server
- **Razvoj:** Mailpit iz `docker-compose.yml`. Ništa ne ide napolje; poruke su na http://localhost:8025.
- **Odbrana: imejl mora stvarno da stigne**, pa se koristi pravi SMTP. Primer za Gmail
  (Google nalog → Bezbednost → verifikacija u 2 koraka → „Lozinke aplikacija“), u `.env`:
  ```
  MAIL_SERVER=smtp.gmail.com
  MAIL_PORT=587
  MAIL_USE_TLS=1
  MAIL_USERNAME=tvoj.nalog@gmail.com
  MAIL_PASSWORD=<16 slova iz "lozinke aplikacije", ne lozinka naloga>
  MAIL_FROM=tvoj.nalog@gmail.com
  ```
  Zatim `docker compose up -d` (`.env` se ne commit-uje). Isprobaj pre odbrane: odobri zahtev nekom
  korisniku sa pravom adresom i proveri da li je poruka stigla (i u Spam).

## Greške
- Slanje se pokušava 3 puta; neuspele poruke su u listi `email_failed` 7 dana.
- Poruke koje se šalju stoje u `email_processing`, pa se posle pada ili gašenja procesa šalju ponovo
  pri sledećem pokretanju (u retkom slučaju može stići dva puta).
- Predviđen je jedan `email-worker` kontejner (sa više procesa u Pool-u).

Log (u njemu se vidi broj procesa koji je poslao imejl): `docker compose logs -f email-worker`
