# Profil – rute i slike

Dopuna uz [`auth-api.md`](auth-api.md): oblik `<User>` i format grešaka su isti.

## Rute

| Metod i putanja | Ko sme | Telo zahteva | Uspešan odgovor |
|---|---|---|---|
| `PATCH /api/users/me` | prijavljen | JSON, samo polja koja se menjaju | `200` + `{"user": <User>}` |
| `PUT /api/users/me/password` | prijavljen | `{"current_password", "new_password"}` | `200` + `{"message": "..."}` |
| `PUT /api/users/me/image` | prijavljen | `multipart/form-data`, polje `image` | `200` + `{"user": <User>}` |
| `GET /api/uploads/profiles/<ime>` | svi | — | slika |

- Polja za izmenu: `first_name`, `last_name`, `email`, `date_of_birth`, `gender`, `country`,
  `street`, `street_number`. Pravila su ista kao pri registraciji. `role` se ovde ne može menjati.
- Promena emaila traži i `current_password` u istom telu.
- Pogrešna trenutna lozinka je `400` (ne `401`, da klijent ne bi odjavio korisnika).
- Zauzet email je `409`.
- Promena lozinke ne odjavljuje već izdate tokene; oni važe do isteka.

## Slike
- Dozvoljeni su JPG, PNG i WEBP do 2 MB. Tip se proverava po sadržaju fajla.
- Zahtev veći od 5 MB (bilo koja ruta) dobija `413`.
- `profile_image` je putanja, npr. `/api/uploads/profiles/ab12….jpg`, ili `null`.
  Klijent ispred nje dodaje adresu Engine-a: `<img src={API_URL + user.profile_image}>`.
- Slanje iz React-a: `FormData` sa poljem `image`; `Content-Type` se **ne** postavlja ručno.

## Slike u drugim delovima (lokacije, ulovi, komentari)
```python
from app.services import image_service

path = image_service.save_image(request.files["image"], "locations")  # InvalidImageError
image_service.delete_image(path)
```
Nova kategorija se dodaje u `CATEGORIES` u `app/routes/uploads.py`.
