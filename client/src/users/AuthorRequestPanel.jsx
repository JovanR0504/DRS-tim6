import { useEffect, useState } from 'react'
import { api, ApiError } from '../api/client.js'
import { useAuth } from '../auth/AuthContext.js'
import { formatDateTime } from '../utils/dates.js'
import { REQUEST_STATUSES } from './requestStatus.js'

// Ribolovac ovde šalje zahtev za ulogu autora i prati šta je admin odlučio.
export default function AuthorRequestPanel() {
  const { refreshUser } = useAuth()
  const [request, setRequest] = useState(null) // poslednji zahtev, ili null
  const [loading, setLoading] = useState(true)
  const [loadFailed, setLoadFailed] = useState(false)
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  useEffect(() => {
    let ignore = false
    async function load() {
      try {
        const data = await api.get('/api/author-requests/me')
        if (!ignore) setRequest(data.request)
      } catch (err) {
        if (!(err instanceof ApiError)) throw err
        if (!ignore) {
          setError(err.message)
          setLoadFailed(true)
        }
      }
      if (!ignore) setLoading(false)
    }
    load()
    return () => {
      ignore = true
    }
  }, [])

  async function handleSubmit() {
    setError('')
    setSubmitting(true)
    try {
      const data = await api.post('/api/author-requests')
      setRequest(data.request)
    } catch (err) {
      if (!(err instanceof ApiError)) throw err
      setError(err.message)
      // 403: uloga je u međuvremenu promenjena, pa osvežavamo korisnika.
      // Greška osvežavanja nije važna: poruka iznad je već prikazana.
      if (err.status === 403) await refreshUser().catch(() => {})
    }
    setSubmitting(false)
  }

  // Nov zahtev je moguć ako ga nije bilo, ili ako je prethodni rešen.
  const canSubmit = !loading && !loadFailed && request?.status !== 'pending'

  return (
    <div className="card profile-panel">
      <h2>Uloga autora</h2>
      <p>Autor može da objavljuje ribolovne lokacije. Zahtev odobrava administrator.</p>

      {error && <p className="alert alert-error" role="alert">{error}</p>}
      {loading && <p className="muted">Učitavanje...</p>}
      {request && (
        <p>
          Poslednji zahtev: <strong>{REQUEST_STATUSES[request.status]}</strong>{' '}
          <span className="muted">(poslat {formatDateTime(request.created_at)})</span>
        </p>
      )}
      {request?.status === 'rejected' && <p>Razlog odbijanja: {request.rejection_reason}</p>}
      {canSubmit && (
        <button type="button" disabled={submitting} onClick={handleSubmit}>
          {submitting ? 'Slanje...' : request ? 'Pošalji nov zahtev' : 'Pošalji zahtev'}
        </button>
      )}
    </div>
  )
}
