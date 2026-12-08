# Auth – dogovor za ceo tim

Ovo pravi član A. Ostali (B, C, D) pišu kod prema ovom dogovoru i pre nego što je auth gotov.
Ako nešto mora da se promeni, menja se prvo ovaj fajl, uz obaveštenje tima.

## REST rute (Engine)

| Metod i putanja | Ko sme | Telo zahteva | Uspešan odgovor |
|---|---|---|---|
| `POST /api/auth/register` | svi | vidi ispod | `201` + `{"user": <User>}` |
| `POST /api/auth/login` | svi | `{"email", "password"}` | `200` + `{"access_token": "...", "user": <User>}` |
| `POST /api/auth/logout` | prijavljen | — | `200` + `{"message": "..."}` |
| `GET /api/auth/me` | prijavljen | — | `200` + `{"user": <User>}` |

**Registracija – telo zahteva:**
```json
{
  "first_name": "Petar",
  "last_name": "Petrović",
  "email": "petar@example.com",
  "password": "tajna123",
  "date_of_birth": "1999-05-21",
  "gender": "male",
  "country": "Srbija",
  "street": "Bulevar oslobođenja",
  "street_number": "12a"
}
```
- `gender`: `male` | `female` | `other`
- lozinka: najmanje 8 karaktera, bar jedno slovo i bar jedna cifra
- datum rođenja u formatu `YYYY-MM-DD`, ne sme biti u budućnosti
- nov korisnik uvek dobija ulogu `fisherman`

**`<User>` – oblik korisnika u svim odgovorima** (nikad ne sadrži lozinku ni heš):
```json
{
  "id": 1,
  "first_name": "Petar",
  "last_name": "Petrović",
  "email": "petar@example.com",
  "date_of_birth": "1999-05-21",
  "gender": "male",
  "country": "Srbija",
  "street": "Bulevar oslobođenja",
  "street_number": "12a",
  "role": "fisherman",
  "profile_image": null,
  "created_at": "2026-12-07T14:38:29"
}
```

## Greške
Uvek `{"error": "<poruka na srpskom>"}`.

| Status | Kada |
|---|---|
| `400` | neispravan unos (validacija); može imati i `"fields": {"email": "..."}` po poljima |
| `401` | nije prijavljen, token je neispravan ili istekao, ili je korisnik odjavljen; pogrešan email ili lozinka |
| `403` | prijavljen je, ali nema potrebnu ulogu |
| `409` | email je već zauzet |
| `429` | nalog je privremeno blokiran posle 3 neuspešne prijave (u poruci piše koliko još minuta) |

## Za frontend (D, i svi koji prave stranice)
- Posle prijave sačuvaj `access_token` i `user`.
- Svaki zaštićen zahtev šalje zaglavlje `Authorization: Bearer <access_token>`.
- Na `401` obriši sačuvani token i preusmeri na stranicu za prijavu.
- WebSocket (Flask-SocketIO): token se šalje pri povezivanju, `io(URL, { auth: { token } })`.

## Za backend (B, C): zaštita ruta
Nalazi se u `engine/app/security.py` (gotovo):

```python
from flask_jwt_extended import jwt_required
from app.models import Role
from app.security import get_current_user, role_required

@bp.get("/api/nesto")
@jwt_required()              # bilo koji prijavljen korisnik
def nesto():
    user = get_current_user()   # objekat User iz baze
    ...

@bp.post("/api/locations")
@role_required(Role.AUTHOR)  # samo autor (vraća 401 ili 403)
def create_location():
    ...

@bp.get("/api/admin/users")
@role_required(Role.ADMIN)   # samo admin
def list_users():
    ...
```

- `role_required` sam proverava i da li je korisnik prijavljen, pa uz njega ne treba `@jwt_required()`.
- `role_required(Role.AUTHOR, Role.ADMIN)` pušta bilo koju od navedenih uloga.
- Provera „da li je ovo moja lokacija“ nije uloga; nju piše vlasnik te rute (npr. `location.author_id == user.id`, inače `403`).

- Uloga se čita iz baze pri svakom zahtevu: promena uloge ili brisanje naloga važi odmah, bez nove prijave.
- Za testove: fixture-i `make_user(role=...)` i `auth_header(user)` iz `tests/conftest.py` (primer u `docs/status.md`).
