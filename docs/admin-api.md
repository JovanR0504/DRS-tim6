# Admin – korisnici

Dopuna uz [`auth-api.md`](auth-api.md): format grešaka i `<User>` su isti.
Zahtevi za ulogu autora su u [`zahtevi-za-autora-api.md`](zahtevi-za-autora-api.md).

| Metod i putanja | Ko sme | Uspešan odgovor |
|---|---|---|
| `GET /api/admin/users?role=author` | admin | `200` + `{"users": [<User>, ...]}`; `role` je opcion |
| `DELETE /api/admin/users/<id>` | admin | `200` + `{"message": "..."}` |

- `role`: `fisherman` | `author` | `admin`; druga vrednost je `400`.
- Admin nalozi (i sopstveni) ne mogu se obrisati: `403`. Nepostojeći korisnik: `404`.
- Uz korisnika se brišu njegovi zahtevi, slika profila, **sve njegove lokacije (sa slikama), ocene,
  omiljene i komentari**; njegov token odmah prestaje da važi.

## Brisanje autora: dogovor (B i C)
Biramo drugi način iz odgovora asistenata: **briše se nalog sa svim podacima**. Nijedna lokacija ne ostaje
bez autora, pa je baza uvek konzistentna. Podatke briše baza (`ON DELETE CASCADE`), a slike sa diska
briše `admin_service.delete_user` posle uspešnog commit-a.

## Strani ključevi ka `users.id` (za nove tabele)
Svaka tabela koja pokazuje na korisnika mora da odredi šta se dešava pri brisanju naloga:
`db.ForeignKey("users.id", ondelete="CASCADE")`. Bez toga brisanje korisnika koji ima takve redove
puca na grešci baze. Ako nova tabela čuva fajlove (slike), dodaj njihovo brisanje u `delete_user`.
