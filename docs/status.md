# Status projekta

Ažurira ga onaj ko spoji pull request u `main`. Datum u formatu DD.MM.

## Gotovo (u `main` ili u otvorenom PR-u)
| Šta | Ko | Gde | Napomena |
|---|---|---|---|
| Osnova repoa: struktura, docker-compose (MySQL, Redis, Engine), app factory, config | A | `main` | `/api/health`, `/api/health/ready` |
| Pipfile.lock, pytest podešavanje | A | `main` | |
| Model `User` + prva migracija + `flask create-admin` | A | `feature/auth` (PR) | Uloge: `fisherman`, `author`, `admin` |

## U toku
| Šta | Ko | Grana |
|---|---|---|
| Registracija, prijava (JWT), Redis blokada, odjava, `role_required` | A | `feature/auth` |
| React + Vite osnova | D | — |

## Spremno za korišćenje od strane drugih
- **Model korisnika:** `from app.models import User, Role, Gender`
  - Spoljni ključ ka korisniku: `db.ForeignKey("users.id")`
- **Auth (prijava, uloge):** dogovor je u [`auth-api.md`](auth-api.md).
  Kod još nije gotov, ali se imena i oblik odgovora neće menjati, pa možete da pišete kod prema tome.

## Rokovi
- **21.12.** kontrolna tačka: autentifikacija, upravljanje korisnicima, ribolovne lokacije.
