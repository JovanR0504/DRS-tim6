# Dnevnik ulova – rute

Dopuna uz [`auth-api.md`](auth-api.md): format grešaka je isti.
Kod: `engine/app/routes/catches.py`, `services/catch_service.py`, model `Catch` (tabela `catches`).

| Metod i putanja | Ko sme | Telo | Uspešan odgovor |
|---|---|---|---|
| `POST /api/catches` | prijavljen | JSON, vidi ispod | `201` + `{"catch": <Ulov>}` |
| `GET /api/catches/me` | prijavljen | — | `200` + `{"catches": [...]}`, najnoviji prvi |
| `PATCH /api/catches/<id>` | vlasnik | samo polja koja se menjaju | `200` + `{"catch": <Ulov>}` |
| `DELETE /api/catches/<id>` | vlasnik | — | `200` + `{"message": "..."}` |
| `PUT /api/catches/<id>/image` | vlasnik | `multipart/form-data`, polje `image` | `200` + `{"catch": <Ulov>}` |
| `DELETE /api/catches/<id>/image` | vlasnik | — | `200` + `{"catch": <Ulov>}` |
| `GET /api/locations/<id>/catches` | **svi** (i bez prijave) | — | `200` + `{"catches": [...], "record": <Ulov> ili null}` |

**Novi ulov:**
```json
{"location_id": 3, "species": "som", "weight_kg": 18.4, "length_cm": 142.0, "caught_on": "2026-12-20"}
```
- `species`: 1–60 karaktera. `weight_kg`: veće od 0, najviše 999.99. `length_cm`: veće od 0, najviše 999.9.
- `caught_on`: `GGGG-MM-DD`, ne sme biti u budućnosti.
- Lokacija mora da postoji (inače `400` sa `fields.location_id`). Ulov se kasnije ne seli na drugu lokaciju.

**`<Ulov>`:**
```json
{"id": 1, "location": {"id": 3, "name": "Tisa kod Titela"},
 "user": {"id": 5, "first_name": "Stefan", "last_name": "Đorđević", "profile_image": null},
 "species": "som", "weight_kg": 18.4, "length_cm": 142.0, "caught_on": "2026-12-20",
 "image": null, "created_at": "2026-12-24T10:00:00"}
```

## Pravila
- Ulov sme da upiše svaki prijavljen korisnik na bilo kojoj postojećoj lokaciji (i autor, i na svojoj).
- Menja i briše samo vlasnik zapisa (`403` za druge, uključujući admina; `404` ako ulov ne postoji).
  Admin briše tuđe ulove tako što briše nalog.
- **Rekord lokacije** je najteža riba na toj lokaciji; kod iste težine važi raniji upis.
- Slika: JPG/PNG/WEBP do 2 MB, kao kod profila; vidi [`profil-api.md`](profil-api.md).
  Prikaz: `GET /api/uploads/catches/<ime>`.
- Brisanje naloga briše i sve ulove tog korisnika i sve ulove na njegovim lokacijama (zajedno sa slikama).

## Za nove delove koda (brisanje lokacije)
Brisanjem lokacije baza briše i njene ulove (`CASCADE`), ali slike ulova ostaju na disku ako se ne obrišu.
Zato `location_service.delete_location` treba da uradi (isto kao sa slikom same lokacije):
```python
catch_images = catch_service.image_paths_for_location(location.id)   # pre brisanja
...  db.session.delete(location); db.session.commit()
catch_service.delete_images(catch_images)                            # posle commit-a
```
