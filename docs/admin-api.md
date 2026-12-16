# Admin – korisnici

Dopuna uz [`auth-api.md`](auth-api.md): format grešaka i `<User>` su isti.
Zahtevi za ulogu autora su u [`zahtevi-za-autora-api.md`](zahtevi-za-autora-api.md).

| Metod i putanja | Ko sme | Uspešan odgovor |
|---|---|---|
| `GET /api/admin/users?role=author` | admin | `200` + `{"users": [<User>, ...]}`; `role` je opcion |
| `DELETE /api/admin/users/<id>` | admin | `200` + `{"message": "..."}` |

- `role`: `fisherman` | `author` | `admin`; druga vrednost je `400`.
- Admin nalozi (i sopstveni) ne mogu se obrisati: `403`. Nepostojeći korisnik: `404`.
- Uz korisnika se brišu njegovi zahtevi i slika profila; njegov token odmah prestaje da važi.

## Strani ključevi ka `users.id` (za nove tabele)
Svaka tabela koja pokazuje na korisnika mora da odredi šta se dešava pri brisanju naloga.
Predlog (treba ga potvrditi sa C): `db.ForeignKey("users.id", ondelete="CASCADE")`.
Bez toga brisanje korisnika koji ima takve redove puca na grešci baze.
