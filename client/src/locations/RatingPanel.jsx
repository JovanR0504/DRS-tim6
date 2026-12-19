import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, ApiError } from '../api/client.js'
import { useAuth } from '../auth/AuthContext.js'

// Ocenjivanje lokacije zvezdicama 1–5 (PUT/DELETE /api/locations/:id/rating).
// Ne prikazuje se autoru lokacije (to odlučuje stranica; Engine ionako vraća 403).
// onChange dobija novi prosek i broj ocena, da ih stranica odmah prikaže.
export default function RatingPanel({ locationId, onChange }) {
  const { user } = useAuth()
  const [myRating, setMyRating] = useState(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  // Moja dosadašnja ocena (samo za prijavljene)
  useEffect(() => {
    if (!user) return
    let ignore = false
    api
      .get(`/api/locations/${locationId}/rating`)
      .then((data) => !ignore && setMyRating(data.rating))
      .catch(() => {}) // bez moje ocene stranica i dalje radi
    return () => {
      ignore = true
    }
  }, [locationId, user])

  if (!user) {
    return (
      <div className="card">
        <p className="muted">
          <Link to="/login" state={{ from: `/locations/${locationId}` }}>Prijavite se</Link> da biste
          ocenili lokaciju.
        </p>
      </div>
    )
  }

  async function send(request) {
    setBusy(true)
    setError('')
    try {
      const data = await request()
      setMyRating(data.rating)
      onChange({ average_rating: data.average_rating, rating_count: data.rating_count })
    } catch (err) {
      if (!(err instanceof ApiError)) throw err
      setError(err.message)
    }
    setBusy(false)
  }

  return (
    <div className="card rating-panel">
      <p className="label">{myRating ? 'Vaša ocena' : 'Ocenite lokaciju'}</p>
      <div className="stars" role="group" aria-label="Ocena od 1 do 5">
        {[1, 2, 3, 4, 5].map((value) => (
          <button
            key={value}
            type="button"
            className={myRating && value <= myRating ? 'star filled' : 'star'}
            onClick={() => send(() => api.put(`/api/locations/${locationId}/rating`, { value }))}
            disabled={busy}
            aria-label={`Ocena ${value}`}
            aria-pressed={myRating === value}
          >
            ★
          </button>
        ))}
      </div>
      {myRating && (
        <button
          type="button"
          className="link-button"
          onClick={() => send(() => api.delete(`/api/locations/${locationId}/rating`))}
          disabled={busy}
        >
          Povuci ocenu
        </button>
      )}
      {error && <p className="field-error">{error}</p>}
    </div>
  )
}
