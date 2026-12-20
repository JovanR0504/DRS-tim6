# Zahtev za ulogu autora – rute

Dopuna uz [`auth-api.md`](auth-api.md): format grešaka i `<User>` su isti.

| Metod i putanja | Ko sme | Telo | Uspešan odgovor |
|---|---|---|---|
| `POST /api/author-requests` | ribolovac | — | `201` + `{"request": <Zahtev>}` |
| `GET /api/author-requests/me` | prijavljen | — | `200` + `{"request": <Zahtev> ili null}` (poslednji) |
| `GET /api/admin/author-requests?status=pending` | admin | — | `200` + `{"requests": [...]}`, najstariji prvi |
| `POST /api/admin/author-requests/<id>/approve` | admin | — | `200` + `{"request": ...}` |
| `POST /api/admin/author-requests/<id>/reject` | admin | `{"reason": "..."}` (1–500) | `200` + `{"request": ...}` |

`<Zahtev>`:
```json
{"id": 1, "status": "pending", "rejection_reason": null,
 "created_at": "2026-12-11T10:00:00", "decided_at": null}
```
- `status`: `pending` | `approved` | `rejected`; filter u admin listi prima iste vrednosti (podrazumevano `pending`).
- Admin odgovori imaju i `"user": <User>`.
- `409`: već postoji zahtev na čekanju, ili je o zahtevu već odlučeno. `404`: zahtev ne postoji.
- Posle odobrenja uloga važi odmah. Klijent treba da osveži korisnika preko `GET /api/auth/me`.
- Imejl o odluci šalje zaseban proces (vidi [`imejl.md`](imejl.md)).

## WebSocket: lista zahteva uživo
Kod: `engine/app/sockets.py` i `client/src/api/socket.js`.

1. Klijent se poveže sa `io(URL, { auth: { token } })`. Bez ispravnog tokena veza se odbija.
2. Server admina dodaje u sobu `admins`. Ostali prijavljeni smeju da se povežu, ali ne dobijaju ova obaveštenja.
3. Kada se zahtev pošalje, odobri ili odbije (ili se korisnik obriše), server sobi `admins` šalje
   `author_requests_changed`, bez podataka.
4. Klijent tada ponovo učita listu preko `GET /api/admin/author-requests`.

Zašto poruka nema podatke: token i uloga se provere pri svakom učitavanju, a lista je tačna i kada neko
obaveštenje promakne. Iz istog razloga klijent listu učita i posle svakog (ponovnog) povezivanja.

Za nova obaveštenja (npr. praćenje lokacije): dodaj svoju sobu u `_connect` i funkciju kao
`notify_author_requests_changed`, i pozovi je posle `commit`-a.
