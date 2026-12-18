# Client (React + Vite)

## Pokretanje
- Lokalno: `cd client` → `npm install` → kopiraj `.env.example` u `.env` → `npm run dev` → http://localhost:5173
  (Engine mora da radi na adresi iz `VITE_API_URL`, podrazumevano http://localhost:5000)
- U Docker-u: `docker compose up --build` iz korena repoa; klijent je na http://localhost:5173
- Provera koda: `npm run lint`, produkcijski build: `npm run build`

## Struktura
```
src/
  main.jsx               ulaz: BrowserRouter + AuthProvider + App
  App.jsx                sve rute i ko sme na koju
  config.js              API_URL i imageUrl(putanja) za slike sa Engine-a
  index.css              zajednički stilovi (forme, dugmad, poruke)
  api/client.js          api.get/post/put/patch/delete – JWT, JSON i greške
  auth/AuthContext.js    useAuth()
  auth/AuthProvider.jsx  stanje prijave (token u localStorage, korisnik sa /api/auth/me)
  auth/ProtectedRoute.jsx  pušta samo prijavljene / određene uloge
  auth/roles.js          ROLES i nazivi uloga na srpskom
  components/            delovi koji se ponavljaju (Layout, NavBar...)
  pages/                 jedna stranica = jedan fajl (LoginPage.jsx, LocationListPage.jsx...)
  utils/validation.js    provere za forme, ista pravila kao na serveru
```

## Kako se pravi nova stranica
1. Napravi `src/pages/NazivPage.jsx`.
2. U `App.jsx` zameni odgovarajući `<PlaceholderPage .../>` svojom komponentom
   (ruta i zaštita po ulozi su već tu).

### Pozivi ka Engine-u
```jsx
import { api, ApiError } from '../api/client.js'

const data = await api.get('/api/locations?water_type=river')   // vraća JSON odgovor
await api.patch('/api/users/me', { country: 'Srbija' })

// Slika: FormData, Content-Type se NE postavlja ručno
const formData = new FormData()
formData.append('image', file)
await api.put('/api/users/me/image', formData)
```
Token se dodaje sam. Kada zahtev ne uspe, baca se `ApiError` sa poljima:
- `status`: HTTP status (`0` znači da server nije dostupan)
- `message`: poruka sa servera (`{"error": ...}`), može odmah da se prikaže korisniku
- `fields`: greške po poljima (`{"email": "..."}`), za prikaz ispod inputa

```jsx
try {
  await api.post('/api/locations', form)
} catch (err) {
  if (err instanceof ApiError) {
    setError(err.message)
    setFieldErrors(err.fields)
  }
}
```
Na `401` uz poslat token sesija se sama briše i zaštićena stranica preusmerava na `/login`.

### Prijavljeni korisnik
```jsx
import { useAuth } from '../auth/AuthContext.js'
import { ROLES } from '../auth/roles.js'

const { user, login, logout, refreshUser, setUser } = useAuth()
// user je null ako niko nije prijavljen; user.role je 'fisherman' | 'author' | 'admin'
```
- `login(email, password)` čuva token i korisnika i vraća korisnika (greška je `ApiError`, npr. `429` za blokadu).
- `setUser(data.user)` posle izmene profila ili slike, da se navigacija odmah osveži.
- `refreshUser()` posle promene uloge (npr. odobren zahtev za autora).
- Posle prijave vrati korisnika tamo gde je krenuo: `location.state?.from || '/'`.

### Slike
```jsx
import { imageUrl } from '../config.js'

<img src={imageUrl(user.profile_image)} alt="" />
```

### Forme
```jsx
import { collectErrors, email, password, required } from '../utils/validation.js'

const errors = collectErrors({
  email: email(form.email),
  password: password(form.password),
})
```
CSS klase u `index.css`: `form`, `field`, `has-error`, `field-error`, `alert alert-error`,
`alert alert-success`, `card`, `muted`, `btn-secondary`, `btn-danger`.

## Rute
| Putanja | Ko sme | Ko pravi stranicu |
|---|---|---|
| `/login`, `/register` | svi | A |
| `/locations`, `/locations/:id` | svi | C |
| `/locations/new`, `/locations/:id/edit` | autor | C |
| `/profile` | prijavljen | B |
| `/admin/users`, `/admin/author-requests` | admin | B |
