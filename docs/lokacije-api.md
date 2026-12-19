# Ribolovne lokacije – rute

Dopuna uz [`auth-api.md`](auth-api.md): format grešaka je isti. Pravi ih član C.

| Metod i putanja | Ko sme | Telo zahteva | Uspešan odgovor |
|---|---|---|---|
| `GET /api/locations` | svi (i neprijavljeni) | — | `200` + `{"locations": [<Lokacija>, ...]}`, najnovije prve |
| `GET /api/locations/<id>` | svi (i neprijavljeni) | — | `200` + `{"location": <Lokacija>}` |
| `POST /api/locations` | autor | JSON, vidi ispod | `201` + `{"location": <Lokacija>}` |
| `PATCH /api/locations/<id>` | autor **te** lokacije | JSON, samo polja koja se menjaju | `200` + `{"location": <Lokacija>}` |
| `DELETE /api/locations/<id>` | autor **te** lokacije | — | `200` + `{"message": "..."}` |
| `PUT /api/locations/<id>/image` | autor **te** lokacije | `multipart/form-data`, polje `image` | `200` + `{"location": <Lokacija>}` |
| `DELETE /api/locations/<id>/image` | autor **te** lokacije | — | `200` + `{"location": <Lokacija>}` (`image` je `null`) |

**Filteri za listu** (svi opcioni, mogu zajedno): `?q=` deo naziva, `?water_type=`, `?difficulty=`,
`?author_id=`, `?fish=` tačan naziv ribe. Neispravna vrednost filtera je `400`.

## Telo zahteva (dodavanje)
```json
{
  "name": "Dunav kod Banatske Palanke",
  "latitude": 44.8234,
  "longitude": 21.3412,
  "water_type": "river",
  "fish_species": ["šaran", "smuđ"],
  "season": "proleće i jesen",
  "time_of_day": "rano jutro",
  "trip_duration": "pola dana",
  "difficulty": "intermediate",
  "recommended_anglers": 2,
  "equipment": "feeder štap, crvi",
  "technique": "zabaciti uz ivicu matice",
  "night_fishing": true,
  "free": false,
  "kid_friendly": false,
  "permit_required": true
}
```

| Polje | Pravilo |
|---|---|
| `name` | 1–120 karaktera |
| `latitude` / `longitude` | broj, −90..90 / −180..180 |
| `water_type` | `river` \| `lake` \| `canal` \| `sea` \| `gravel_pit` \| `other` |
| `fish_species` | lista od 1 do 10 naziva (svaki 1–60), bez ponavljanja (velika/mala slova se ne razlikuju) |
| `season`, `time_of_day` | 1–100 karaktera |
| `trip_duration` | 1–50 karaktera |
| `difficulty` | `beginner` \| `intermediate` \| `advanced` |
| `recommended_anglers` | ceo broj 1–50 |
| `equipment`, `technique` | 1–2000 karaktera |
| `night_fishing`, `free`, `kid_friendly`, `permit_required` | `true`/`false`, opciono (podrazumevano `false`) |

- Sva polja osim oznaka su obavezna pri dodavanju. Razmaci na krajevima teksta se uklanjaju.
- Nepoznato polje (npr. `author_id`, `image`) je `400`: autor je uvek prijavljeni korisnik.
- Pri izmeni važe ista pravila; `fish_species`, ako se pošalje, **zamenjuje** celu listu.
- Slika lokacije se šalje posebnom rutom, posle dodavanja (vidi ispod).

## Slika lokacije
- Ista pravila kao za sliku profila ([`profil-api.md`](profil-api.md)): JPG, PNG ili WEBP do 2 MB,
  tip se proverava po sadržaju fajla.
- Nova slika zamenjuje staru (stara se briše sa diska).
- `image` je putanja, npr. `/api/uploads/locations/ab12….jpg`, ili `null`; klijent dodaje adresu
  Engine-a ispred: `<img src={API_URL + location.image}>`.
- Forma u React-u: prvo `POST /api/locations` (JSON), pa sa dobijenim `id` `PUT .../image` (`FormData`).

## `<Lokacija>` – oblik u odgovorima
Sva polja iz tela zahteva, plus:
```json
{
  "id": 1,
  "author": {"id": 2, "first_name": "Marko", "last_name": "Petrović", "profile_image": null},
  "image": null,
  "average_rating": 4.33,
  "rating_count": 3,
  "favorite_count": 5,
  "comment_count": 2,
  "created_at": "2026-12-16T18:00:00",
  "updated_at": "2026-12-16T18:00:00"
}
```

`average_rating` je prosek ocena zaokružen na 2 decimale, ili `null` ako lokacija nema ocena.

## Ocene
| Metod i putanja | Ko sme | Telo zahteva | Uspešan odgovor |
|---|---|---|---|
| `GET /api/locations/<id>/rating` | prijavljen | — | `200` + `{"rating": 4}` ili `{"rating": null}` (moja ocena) |
| `PUT /api/locations/<id>/rating` | prijavljen, **osim autora te lokacije** | `{"value": 1..5}` | `200` + `{"rating": 4, "average_rating": 4.33, "rating_count": 3}` |
| `DELETE /api/locations/<id>/rating` | prijavljen | — | `200` + `{"rating": null, "average_rating": ..., "rating_count": ...}` |

- Jedan korisnik ima jednu ocenu po lokaciji; ponovni `PUT` menja postojeću ocenu.
- `value` mora biti ceo broj od 1 do 5 (`4.5` i `"4"` su `400`).
- Autor ne ocenjuje sopstvenu lokaciju (odgovor asistenata): `403`. Drugi autori smeju da ocene tuđe lokacije.
- Brisanje ocene koja ne postoji: `404`.

## Omiljene
| Metod i putanja | Ko sme | Uspešan odgovor |
|---|---|---|
| `GET /api/locations/favorites` | prijavljen | `200` + `{"locations": [<Lokacija>, ...]}` – moje omiljene, poslednje dodata prva |
| `GET /api/locations/<id>/favorite` | prijavljen | `200` + `{"favorite": true}` ili `false` |
| `PUT /api/locations/<id>/favorite` | prijavljen, **osim autora te lokacije** | `200` + `{"favorite": true, "favorite_count": 5}` |
| `DELETE /api/locations/<id>/favorite` | prijavljen | `200` + `{"favorite": false, "favorite_count": 4}` |

- Telo zahteva se ne šalje.
- `PUT` i `DELETE` se smeju ponoviti: dodavanje već omiljene ili uklanjanje lokacije koja nije
  omiljena nije greška, pa dugme na klijentu samo šalje jedno ili drugo.
- Autor ne dodaje sopstvenu lokaciju u omiljene (`403`): specifikacija kaže „ostali korisnici“, a broj
  omiljenih utiče na listu najpopularnijih lokacija.

## Komentari
| Metod i putanja | Ko sme | Telo zahteva | Uspešan odgovor |
|---|---|---|---|
| `GET /api/locations/<id>/comments` | svi (i neprijavljeni) | — | `200` + `{"comments": [<Komentar>, ...]}`, najnoviji prvi |
| `POST /api/locations/<id>/comments` | prijavljen (i autor lokacije) | `{"title", "text"}` | `201` + `{"comment": <Komentar>}` |
| `PATCH /api/comments/<id>` | onaj ko je napisao komentar | samo polja koja se menjaju | `200` + `{"comment": <Komentar>}` |
| `DELETE /api/comments/<id>` | onaj ko je napisao komentar, ili admin | — | `200` + `{"message": "..."}` |

- `title`: 1–100 karaktera, `text`: 1–2000 karaktera; razmaci na krajevima se uklanjaju.
- Admin sme da obriše bilo koji komentar (neprimeren sadržaj), ali ne i da ga menja.
- Slika komentara (opciono) i imejl autoru lokacije dolaze u sledećem koraku.

`<Komentar>`:
```json
{
  "id": 7,
  "location_id": 1,
  "user": {"id": 5, "first_name": "Ana", "last_name": "Stojanović", "profile_image": null},
  "title": "Odlično mesto",
  "text": "Uhvatio sam tri šarana.",
  "image": null,
  "created_at": "2026-12-19T14:00:00",
  "updated_at": "2026-12-19T14:00:00"
}
```

## Greške
| Status | Kada |
|---|---|
| `400` | neispravan unos; `"fields": {"latitude": "..."}` po poljima |
| `401` | nije prijavljen (dodavanje, izmena, brisanje) |
| `403` | nije autor, ili menja/briše tuđu lokaciju |
| `404` | lokacija ne postoji |

## Brisanje
- Brisanje lokacije briše i njenu sliku sa diska, njene ribe, ocene i oznake „omiljena“ i komentare – `ON DELETE CASCADE`.
- Dogovor sa B: kada admin obriše autora, brišu se i sve njegove lokacije.
- Kada se obriše bilo koji korisnik, brišu se i njegove ocene, omiljene i komentari.
