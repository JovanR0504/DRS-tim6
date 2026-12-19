import { useEffect, useState } from 'react'
import { api, ApiError } from '../api/client.js'
import { useAuth } from '../auth/AuthContext.js'

// Dugme "Dodaj u omiljene / Ukloni iz omiljenih" (PUT/DELETE /api/locations/:id/favorite).
// Ne prikazuje se autoru lokacije. onChange dobija novi broj omiljenih.
export default function FavoriteButton({ locationId, count, onChange }) {
  const { user } = useAuth()
  const [favorite, setFavorite] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    if (!user) return
    let ignore = false
    api
      .get(`/api/locations/${locationId}/favorite`)
      .then((data) => !ignore && setFavorite(data.favorite))
      .catch(() => {})
    return () => {
      ignore = true
    }
  }, [locationId, user])

  const countText = `Omiljena kod ${count} korisnika`

  // Neprijavljen korisnik vidi samo broj
  if (!user) return <p className="card muted">{countText}</p>

  async function toggle() {
    setBusy(true)
    setError('')
    try {
      const url = `/api/locations/${locationId}/favorite`
      // PUT i DELETE se smeju ponoviti, pa dugme samo šalje suprotno od trenutnog stanja
      const data = favorite ? await api.delete(url) : await api.put(url)
      setFavorite(data.favorite)
      onChange({ favorite_count: data.favorite_count })
    } catch (err) {
      if (!(err instanceof ApiError)) throw err
      setError(err.message)
    }
    setBusy(false)
  }

  return (
    <div className="card favorite-panel">
      <button
        type="button"
        className={favorite ? 'btn-secondary favorite-on' : 'btn-secondary'}
        onClick={toggle}
        disabled={busy}
        aria-pressed={favorite}
      >
        {favorite ? '♥ U omiljenima' : '♡ Dodaj u omiljene'}
      </button>
      <p className="muted small">{countText}</p>
      {error && <p className="field-error">{error}</p>}
    </div>
  )
}
