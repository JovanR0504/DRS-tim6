# Status projekta

Ažurira ga onaj ko spoji pull request u `main`. Datum u formatu DD.MM.

## Gotovo (u `main` ili u otvorenom PR-u)
| Šta | Ko | Gde | Napomena |
|---|---|---|---|
| Osnova repoa: struktura, docker-compose (MySQL, Redis, Engine), app factory, config | A | `main` | `/api/health`, `/api/health/ready` |
| Pipfile.lock, pytest podešavanje | A | `main` | |
| Model `User` + prva migracija + `flask create-admin` | A | `main` | Uloge: `fisherman`, `author`, `admin` |
| Registracija `POST /api/auth/register` | A | `feature/auth-registracija` (PR) | prema `auth-api.md` |
| Prijava `POST /api/auth/login` (JWT) + Redis blokada posle 3 promašaja na 15 min | A | `feature/auth-registracija` (PR) | ključevi `login_fail:<email>`, `login_block:<email>` |
| Posebna test baza `<ime>_test` za pytest | A | `feature/auth-registracija` (PR) | vidi README → Testovi |

## U toku
| Šta | Ko | Grana |
|---|---|---|
| Odjava (crna lista), `GET /api/auth/me`, `role_required`, `get_current_user` | A | sledeći PR |
| Stranice Login i Register | A | posle React osnove |
| React + Vite osnova | D | — |

## Spremno za korišćenje od strane drugih
- **Model korisnika:** `from app.models import User, Role, Gender`
  - Spoljni ključ ka korisniku: `db.ForeignKey("users.id")`
- **Auth (prijava, uloge):** dogovor je u [`auth-api.md`](auth-api.md).
  Kod još nije gotov, ali se imena i oblik odgovora neće menjati, pa možete da pišete kod prema tome.

## Rokovi
- **21.12.** kontrolna tačka: autentifikacija, upravljanje korisnicima, ribolovne lokacije.
