import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api, ApiError } from '../api/client.js'
import { useAuth } from '../auth/AuthContext.js'
import { imageUrl } from '../config.js'
import CommentSection from '../locations/CommentSection.jsx'
import FavoriteButton from '../locations/FavoriteButton.jsx'
import RatingPanel from '../locations/RatingPanel.jsx'
import { DIFFICULTIES, TAGS, WATER_TYPES, formatRating } from '../locations/labels.js'
import './LocationPages.css'

// Detalji lokacije (GET /api/locations/:id). Javna stranica; ocena, omiljene i
// komentari imaju svoje komponente. Autor lokacije vidi dugmad za izmenu i brisanje.
export default function LocationDetailPage() {
  const { id } = useParams()
  const { user } = useAuth()
  const navigate = useNavigate()

  const [location, setLocation] = useState(null)
  const [error, setError] = useState('')
  const [deleting, setDeleting] = useState(false)

  useEffect(() => {
    let ignore = false
    async function load() {
      try {
        const data = await api.get(`/api/locations/${id}`)
        if (!ignore) setLocation(data.location)
      } catch (err) {
        if (!(err instanceof ApiError)) throw err
        if (!ignore) setError(err.status === 404 ? 'Lokacija ne postoji.' : err.message)
      }
    }
    load()
    return () => {
      ignore = true
    }
  }, [id])

  // Ocena i omiljene vraćaju nove brojeve; menjamo samo ta polja lokacije.
  function updateLocation(changes) {
    setLocation((current) => ({ ...current, ...changes }))
  }

  async function handleDelete() {
    if (!window.confirm(`Obrisati lokaciju "${location.name}"? Ovo se ne može poništiti.`)) return
    setDeleting(true)
    try {
      await api.delete(`/api/locations/${id}`)
      navigate('/locations', { replace: true })
    } catch (err) {
      if (!(err instanceof ApiError)) throw err
      setError(err.message)
      setDeleting(false)
    }
  }

  if (error && !location) {
    return (
      <section>
        <div className="alert alert-error" role="alert">{error}</div>
        <p><Link to="/locations">← Nazad na lokacije</Link></p>
      </section>
    )
  }
  if (!location) return <p className="muted">Učitavanje...</p>

  // Samo za prikaz dugmadi; pravo proverava Engine (403 za tuđu lokaciju).
  const isAuthor = user?.id === location.author.id
  const tags = Object.entries(TAGS).filter(([field]) => location[field])

  return (
    <article className="location-detail">
      <p><Link to="/locations">← Nazad na lokacije</Link></p>

      {error && <div className="alert alert-error" role="alert">{error}</div>}

      <div className="page-header">
        <div>
          <h1>{location.name}</h1>
          <p className="muted">
            Autor: {location.author.first_name} {location.author.last_name} ·{' '}
            {formatRating(location.average_rating, location.rating_count)}
          </p>
        </div>
        {isAuthor && (
          <div className="actions">
            <Link to={`/locations/${location.id}/edit`} className="button-link">Izmeni</Link>
            <button type="button" className="btn-danger" onClick={handleDelete} disabled={deleting}>
              {deleting ? 'Brisanje...' : 'Obriši'}
            </button>
          </div>
        )}
      </div>

      {location.image && (
        <img src={imageUrl(location.image)} alt={location.name} className="location-detail-image" />
      )}

      {tags.length > 0 && (
        <div className="tags">
          {tags.map(([field, label]) => <span key={field} className="tag">{label}</span>)}
        </div>
      )}

      <div className="detail-columns">
        <dl className="card details">
          <dt>Tip vode</dt>
          <dd>{WATER_TYPES[location.water_type]}</dd>
          <dt>Ciljne ribe</dt>
          <dd>{location.fish_species.join(', ')}</dd>
          <dt>Težina</dt>
          <dd>{DIFFICULTIES[location.difficulty]}</dd>
          <dt>Sezona</dt>
          <dd>{location.season}</dd>
          <dt>Doba dana</dt>
          <dd>{location.time_of_day}</dd>
          <dt>Trajanje izleta</dt>
          <dd>{location.trip_duration}</dd>
          <dt>Preporučen broj ribolovaca</dt>
          <dd>{location.recommended_anglers}</dd>
          <dt>Koordinate</dt>
          <dd>{location.latitude}, {location.longitude}</dd>
        </dl>

        <div className="side-panel">
          {isAuthor ? (
            <p className="card muted">Ovo je vaša lokacija; ocene i omiljene daju drugi korisnici.</p>
          ) : (
            <>
              <RatingPanel locationId={location.id} onChange={updateLocation} />
              <FavoriteButton
                locationId={location.id}
                count={location.favorite_count}
                onChange={updateLocation}
              />
            </>
          )}
        </div>
      </div>

      <section className="card text-block">
        <h2>Oprema i mamci</h2>
        <p>{location.equipment}</p>
        <h2>Koraci i tehnika</h2>
        <p>{location.technique}</p>
      </section>

      <CommentSection locationId={location.id} />
    </article>
  )
}
