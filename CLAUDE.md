# DRS tim 6 – pravila projekta

Ovaj fajl čitaju AI alati (Claude Code direktno; Cursor, Antigravity i ostali preko AGENTS.md).
Pravila važe za sve članove tima. Dopunjujte ga kada se dogovorite oko nečeg novog.

## Projekat
Platforma za razmenu ribolovnih lokacija i ulova (DRS 2026/2027).

Pre rada pročitaj:
- `docs/specifikacija.md` – šta aplikacija treba da radi
- `docs/podela-rada.md` – ko radi koji deo (pitaj korisnika koji deo on radi, ako to nije rekao)
- `docs/status.md` – šta je gotovo, šta je u toku i šta drugi mogu da koriste
- `docs/auth-api.md` – dogovor za prijavu, uloge i zaštitu ruta (koristi ova imena, ne izmišljaj svoja)
- `docs/odgovori-asistenata.md` – odgovori asistenata; **imaju prednost** nad našim pretpostavkama

Ne menjaj kod koji pripada delu drugog člana tima bez dogovora; ako ti nešto iz tuđeg dela treba,
predloži izmenu korisniku umesto da je sam napraviš.

Arhitektura: Client (React) ↔ Engine (Flask) ↔ MySQL / Redis / Open-Meteo.
Klijent priča **samo** sa Engine-om (REST + WebSocket). Samo Engine pristupa bazi, Redis-u i vremenskom API-ju.

## Tehnologije (ne menjati bez dogovora tima)
- `engine/`: Python 3.11, Flask, Flask-SQLAlchemy + Flask-Migrate, PyMySQL, redis-py,
  Flask-JWT-Extended, Flask-SocketIO, Flask-CORS, marshmallow, pipenv
- `client/`: React + Vite, obični CSS, socket.io-client (WebSocket)
- Baza: MySQL 8 (SQLite je zabranjen specifikacijom). Keš: Redis 7.
- **Nove biblioteke se ne dodaju bez pitanja.** Predloži biblioteku i obrazloži, pa čekaj odobrenje.

## Struktura engine-a
- `app/__init__.py` – `create_app()` (app factory)
- `app/config.py` – konfiguracija iz environment promenljivih
- `app/extensions.py` – db, migrate, jwt, cors, socketio, Redis (`get_redis()`)
- `app/models/` – SQLAlchemy modeli, jedan fajl po modelu, uvezen u `models/__init__.py`
- `app/schemas/` – marshmallow šeme (validacija ulaza, oblik izlaza)
- `app/routes/` – blueprint-i, svi pod `/api/...`, registrovani u `routes/__init__.py`
- `app/services/` – poslovna logika; rute su tanke i pozivaju servise
- `app/sockets.py` – WebSocket: povezivanje, sobe i obaveštenja
- `app/workers/` – posao u zasebnim procesima (imejl, PDF, ocena prognoze)

## Zahtevi asistenata (detalji u `docs/odgovori-asistenata.md`)
- Zasebni procesi se rade bibliotekom **`multiprocessing`** (`Process`/`Pool`). Redis red, RQ ili Celery
  smeju samo kao dodatak, nikad umesto `multiprocessing`.
- Circuit breaker (stanja u Redis-u), keširanje, invalidacija keša i algoritam ocene prognoze pišemo sami –
  ne gotova biblioteka.
- Imejl na odbrani ide preko pravog SMTP-a (Gmail app password, Brevo...); Mailpit samo u razvoju.
- Autor ne ocenjuje sopstvenu lokaciju.
- Svako na odbrani mora da objasni bilo koji deo projekta: kod piši jednostavno i komentariši zašto.
- `tests/` – pytest testovi

## Konvencije
- Kod (imena promenljivih, funkcija) na engleskom; komentari i poruke korisniku na srpskom (latinica).
- JSON odgovor greške: `{"error": "<poruka za korisnika>"}` + odgovarajući HTTP status
  (400 validacija, 401 nije prijavljen, 403 nema pravo, 404 ne postoji, 409 konflikt).
- Validacija i na klijentu i na serveru. Server nikad ne veruje klijentu.
- Lozinke samo hešovane (`werkzeug.security`).
- Redis ključevi imaju prefiks po nameni i **uvek TTL** gde ima smisla, npr.
  `login_fail:<email>`, `login_block:<email>`, `jwt_blacklist:<jti>`, `cache:...`.
- Tajne (lozinke, ključevi, JWT secret) samo u `.env`, koji nije u git-u. Novu promenljivu dodaj i u `.env.example`.

## Način rada
- Mali koraci: jedan zahtev = jedna funkcionalnost. Menjaj samo fajlove potrebne za taj korak.
- Pre većeg posla predloži plan i sačekaj odobrenje.
- Za svaku novu funkcionalnost napiši i pytest test, uključujući neispravan unos i greške.
- Posle svake izmene ukratko navedi koje fajlove si promenio i zašto.
- Rad ide na granu `feature/<opis>`, u `main` samo preko pull request-a koji je neko pregledao.
- Kada je posao na grani gotov, predloži naslov i opis pull request-a prema šablonu
  `.github/pull_request_template.md` (na osnovu `git log main..HEAD` i `git diff main`).
  Ako je `gh` instaliran i korisnik to traži, PR se može otvoriti sa `gh pr create`.
- Pre push-a uvek pitaj korisnika; push i spajanje u `main` su odluka člana tima.

## Komande
- Ceo sistem: `docker compose up --build` (iz korena repoa)
- Samo baza i Redis: `docker compose up -d mysql redis`
- Engine lokalno: `cd engine` → `pipenv install --dev` → `pipenv run python run.py`
- Testovi: `cd engine` → `pipenv run pytest`
- Migracije: `cd engine` → `pipenv run flask db migrate -m "opis"` → `pipenv run flask db upgrade`
  (Docker kontejner engine-a sam radi `db upgrade` pri pokretanju)
- Admin nalog: `cd engine` → `pipenv run flask create-admin` (podaci iz `ADMIN_EMAIL`/`ADMIN_PASSWORD` u `.env`)
- Podaci za demo: `cd engine` → `pipenv run flask seed` (admin + 3 autora + 5 ribolovaca + zahtevi; lozinka `Ribolov123`).
  Novi podaci (lokacije, ulovi...) se dodaju u `app/seed.py` kao nova funkcija; seed se sme pokrenuti više puta.
