# Status projekta

Ažurira ga onaj ko spoji pull request u `main`. Datum u formatu DD.MM.

## Gotovo (u `main` ili u otvorenom PR-u)
| Šta | Ko | Gde | Napomena |
|---|---|---|---|
| Osnova repoa: struktura, docker-compose (MySQL, Redis, Engine), app factory, config | A | `main` | `/api/health`, `/api/health/ready` |
| Pipfile.lock, pytest podešavanje, šablon za PR | A | `main` | |
| Model `User` + prva migracija + `flask create-admin` | A | `main` | Uloge: `fisherman`, `author`, `admin` |
| Registracija `POST /api/auth/register` | A | `main` | prema `auth-api.md` |
| Prijava `POST /api/auth/login` (JWT) + Redis blokada posle 3 promašaja na 15 min | A | `main` | ključevi `login_fail:<email>`, `login_block:<email>` |
| Posebna test baza `<ime>_test` za pytest | A | `main` | vidi README → Testovi |
| Odjava `POST /api/auth/logout` (crna lista u Redis-u), `GET /api/auth/me` | A | `main` | ključ `jwt_blacklist:<jti>`, TTL = preostalo trajanje tokena |
| `role_required`, `get_current_user` (`app/security.py`) + test pomoćnici `make_user`, `auth_header` | A | `main` | **backend auth je kompletan** |
| Izmena profila, promena lozinke, slika profila (11.12.) | B | `main` | backend; rute u [`profil-api.md`](profil-api.md) |
| Zahtev za ulogu autora: slanje, admin lista, odobravanje i odbijanje (11.12.) | B | `main` | backend; rute u [`zahtevi-za-autora-api.md`](zahtevi-za-autora-api.md); **nova migracija** |
| Admin: lista i brisanje korisnika (11.12.) | B | `main` | backend; rute i pravilo za strane ključeve u [`admin-api.md`](admin-api.md) |
| Imejl o odluci u zasebnom procesu (`email-worker` + Mailpit) (14.12.) | B | `main` | `email_service.enqueue(...)` mogu da koriste i drugi; vidi [`imejl.md`](imejl.md) |
| Imejl: slanje preko `multiprocessing.Pool` (24.12.) | B | `main` | ispunjava pravilo asistenata; za odbranu podesiti pravi SMTP (`MAIL_*`), vidi [`imejl.md`](imejl.md) |
| Dnevnik ulova: beleženje, izmena, brisanje, slika, ulovi i rekord lokacije (24.12.) | B | `feature/dnevnik-ulova` | backend; rute u [`dnevnik-ulova-api.md`](dnevnik-ulova-api.md); **nova migracija**; demo ulovi u `flask seed`; **C: pri brisanju lokacije obrisati i slike ulova (uputstvo u dokumentu)** |
| Podaci za demo: `flask seed` (admin, 3 autora, 5 ribolovaca, zahtevi u sva 3 stanja) (16.12.) | A | `main` | lozinka `Ribolov123`; svako dodaje svoje podatke u `app/seed.py` |
| React + Vite osnova: rutiranje, layout, API klijent sa JWT-om, zaštićene rute po ulozi, Dockerfile klijenta (18.12.) | D | `main` | uputstvo u [`client/README.md`](../client/README.md) |
| Stranice Prijava i Registracija (`/login`, `/register`) (19.12.) | A | `main` | posle prijave vraća na započetu stranicu; poruke za 401, 429 (blokada) i nedostupan server; posle registracije odmah prijavljen; `components/FormField.jsx` mogu da koriste svi |
| Stranice Korisnici i Zahtevi za autora (admin) i Moj profil (`/admin/users`, `/admin/author-requests`, `/profile`) (20.12.) | A (deo B) | `main` | zajednička polja korisnika u `client/src/users/userFields.js` (koristi ih i registracija); `formatDateTime` u `utils/dates.js` i `users/Avatar.jsx` mogu da koriste svi |
| WebSocket: admin vidi zahteve za autora u realnom vremenu (20.12.) | A (deo B) | `feature/websocket-zahtevi` | opis u [`zahtevi-za-autora-api.md`](zahtevi-za-autora-api.md); **nova biblioteka `socket.io-client`: pokreni `npm install` u `client`**; sobe i povezivanje u `engine/app/sockets.py` mogu da koriste i drugi |

## U toku
| Šta | Ko | Grana |
|---|---|---|
| Ribolovne lokacije (CRUD, ocene, omiljene, komentari) | C | — |

## Spremno za korišćenje od strane drugih
- **Frontend** (posle spajanja `feature/client-osnova`): `api.get/post/...` iz `client/src/api/client.js`,
  `useAuth()`, `ROLES`, `imageUrl()`, provere iz `utils/validation.js`. Rute i zaštita već postoje u `App.jsx`;
  svoju stranicu ubaci umesto `PlaceholderPage` – detalji u [`client/README.md`](../client/README.md).
- **Model korisnika:** `from app.models import User, Role, Gender`
  - Spoljni ključ ka korisniku: `db.ForeignKey("users.id")`
- **Zaštita ruta:** `from app.security import role_required, get_current_user` i
  `from flask_jwt_extended import jwt_required` – primeri u [`auth-api.md`](auth-api.md).
- **Testovi sa prijavljenim korisnikom** (fixture-i iz `tests/conftest.py`):
  ```python
  def test_nesto(db_client, make_user, auth_header):
      author = make_user(role=Role.AUTHOR)
      response = db_client.post("/api/locations", json={...}, headers=auth_header(author))
  ```

- **Čuvanje slika** (posle spajanja `feature/profil`): `from app.services import image_service`
  – primer u [`profil-api.md`](profil-api.md).

## Rokovi
- **23.12.** kontrolna tačka: autentifikacija, upravljanje korisnicima, ribolovne lokacije.
