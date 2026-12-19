import { useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { api, ApiError } from '../api/client.js'
import { useAuth } from '../auth/AuthContext.js'
import { ROLES } from '../auth/roles.js'
import { imageUrl } from '../config.js'
import { DIFFICULTIES, TAGS, WATER_TYPES, formatRating } from '../locations/labels.js'
import './LocationPages.css'

// Filteri koje Engine prima na GET /api/locations (docs/lokacije-api.md)
const FILTERS = ['q', 'water_type', 'difficulty', 'fish']

// Lista lokacija sa filterima. Javna stranica: vide je i neprijavljeni.
// Filteri se čuvaju u adresi (?water_type=lake...), pa se pretraga može
// osvežiti, podeliti linkom ili vratiti dugmetom "nazad".
export default function LocationListPage() {
  const { user } = useAuth()
  const [searchParams, setSearchParams] = useSearchParams()
  const [locations, setLocations] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  // Svaka promena adrese ponovo učitava listu.
  useEffect(() => {
    // Ako korisnik brzo promeni filtere, odgovor starog zahteva se zanemaruje.
    let ignore = false
    async function load() {
      setLoading(true)
      setError('')
      try {
        const data = await api.get(`/api/locations?${searchParams.toString()}`)
        if (!ignore) setLocations(data.locations)
      } catch (err) {
        if (!(err instanceof ApiError)) throw err
        if (!ignore) setError(err.message)
      }
      if (!ignore) setLoading(false)
    }
    load()
    return () => {
      ignore = true
    }
  }, [searchParams])

  const hasFilters = FILTERS.some((name) => searchParams.get(name))

  return (
    <section>
      <div className="page-header">
        <h1>Ribolovne lokacije</h1>
        {user?.role === ROLES.AUTHOR && (
          <Link to="/locations/new" className="button-link">
            + Nova lokacija
          </Link>
        )}
      </div>

      {/* key: kada se adresa promeni (npr. dugme "nazad"), forma se pravi iznova
          sa vrednostima iz nove adrese. */}
      <FilterForm
        key={searchParams.toString()}
        searchParams={searchParams}
        onSearch={setSearchParams}
        hasFilters={hasFilters}
      />

      {error && (
        <div className="alert alert-error" role="alert">
          {error}
        </div>
      )}

      {loading ? (
        <p className="muted">Učitavanje...</p>
      ) : (
        !error &&
        (locations.length === 0 ? (
          <p className="muted">
            {hasFilters ? 'Nijedna lokacija ne odgovara pretrazi.' : 'Još nema objavljenih lokacija.'}
          </p>
        ) : (
          <ul className="location-grid">
            {locations.map((location) => (
              <li key={location.id}>
                <LocationCard location={location} />
              </li>
            ))}
          </ul>
        ))
      )}
    </section>
  )
}

// Forma sa filterima. Vrednosti idu u adresu (i do servera) tek na "Pretraži".
function FilterForm({ searchParams, onSearch, hasFilters }) {
  const [form, setForm] = useState(() =>
    Object.fromEntries(FILTERS.map((name) => [name, searchParams.get(name) || ''])),
  )

  function handleChange(event) {
    const { name, value } = event.target
    setForm((current) => ({ ...current, [name]: value }))
  }

  function handleSubmit(event) {
    event.preventDefault()
    // Prazni filteri se ne šalju
    const params = {}
    for (const name of FILTERS) {
      if (form[name].trim()) params[name] = form[name].trim()
    }
    onSearch(params)
  }

  return (
    <form className="filters card" onSubmit={handleSubmit}>
      <div className="field">
        <label htmlFor="q">Naziv</label>
        <input id="q" name="q" value={form.q} onChange={handleChange} placeholder="npr. Dunav" />
      </div>
      <div className="field">
        <label htmlFor="fish">Riba</label>
        <input id="fish" name="fish" value={form.fish} onChange={handleChange} placeholder="npr. šaran" />
      </div>
      <div className="field">
        <label htmlFor="water_type">Tip vode</label>
        <select id="water_type" name="water_type" value={form.water_type} onChange={handleChange}>
          <option value="">Svi</option>
          {Object.entries(WATER_TYPES).map(([value, label]) => (
            <option key={value} value={value}>{label}</option>
          ))}
        </select>
      </div>
      <div className="field">
        <label htmlFor="difficulty">Težina</label>
        <select id="difficulty" name="difficulty" value={form.difficulty} onChange={handleChange}>
          <option value="">Sve</option>
          {Object.entries(DIFFICULTIES).map(([value, label]) => (
            <option key={value} value={value}>{label}</option>
          ))}
        </select>
      </div>
      <div className="filter-buttons">
        <button type="submit">Pretraži</button>
        {hasFilters && (
          <button type="button" className="btn-secondary" onClick={() => onSearch({})}>
            Poništi
          </button>
        )}
      </div>
    </form>
  )
}

// Jedna lokacija u listi; cela kartica je link ka detaljima.
function LocationCard({ location }) {
  const tags = Object.entries(TAGS).filter(([field]) => location[field])

  return (
    <Link to={`/locations/${location.id}`} className="location-card card">
      {location.image ? (
        <img src={imageUrl(location.image)} alt="" className="location-card-image" />
      ) : (
        <div className="location-card-image placeholder" aria-hidden="true">🎣</div>
      )}
      <div className="location-card-body">
        <h2>{location.name}</h2>
        <p className="muted">
          {WATER_TYPES[location.water_type]} · {DIFFICULTIES[location.difficulty]}
        </p>
        <p>{location.fish_species.join(', ')}</p>
        <p className="rating">{formatRating(location.average_rating, location.rating_count)}</p>
        {tags.length > 0 && (
          <div className="tags">
            {tags.map(([field, label]) => (
              <span key={field} className="tag">{label}</span>
            ))}
          </div>
        )}
        <p className="muted small">
          Autor: {location.author.first_name} {location.author.last_name}
        </p>
      </div>
    </Link>
  )
}
