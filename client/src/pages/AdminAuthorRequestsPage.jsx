import { useEffect, useState } from 'react'
import { api, ApiError } from '../api/client.js'
import FormField from '../components/FormField.jsx'
import Avatar from '../users/Avatar.jsx'
import { REQUEST_STATUSES } from '../users/requestStatus.js'
import { formatDateTime } from '../utils/dates.js'
import { required } from '../utils/validation.js'
import './UserPages.css'

// Admin: zahtevi za ulogu autora (docs/zahtevi-za-autora-api.md).
// Zahtev na čekanju se odobrava ili odbija uz razlog; korisniku o tome stiže imejl.
export default function AdminAuthorRequestsPage() {
  const [status, setStatus] = useState('pending')
  const [requests, setRequests] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')

  useEffect(() => {
    // Ako admin brzo promeni filter, odgovor starog zahteva se zanemaruje.
    let ignore = false
    async function load() {
      setLoading(true)
      setError('')
      try {
        const data = await api.get(`/api/admin/author-requests?status=${status}`)
        if (!ignore) setRequests(data.requests)
      } catch (err) {
        if (!(err instanceof ApiError)) throw err
        if (!ignore) {
          setRequests([])
          setError(err.message)
        }
      }
      if (!ignore) setLoading(false)
    }
    load()
    return () => {
      ignore = true
    }
  }, [status])

  function removeRequest(id) {
    setRequests((current) => current.filter((r) => r.id !== id))
  }

  // Šalje odluku i sklanja zahtev iz liste. Vraća grešku koju prikazuje forma
  // za odbijanje (npr. neispravan razlog), ili null ako je sve rešeno ovde.
  async function decide(request, action, body) {
    setError('')
    setMessage('')
    const name = `${request.user.first_name} ${request.user.last_name}`
    try {
      await api.post(`/api/admin/author-requests/${request.id}/${action}`, body)
    } catch (err) {
      if (!(err instanceof ApiError)) throw err
      if (err.fields.reason) return err.fields.reason
      setError(`${name}: ${err.message}`)
      // 404: nalog je u međuvremenu obrisan; 409: drugi admin je već odlučio
      if (err.status === 404 || err.status === 409) removeRequest(request.id)
      return null
    }
    removeRequest(request.id)
    setMessage(`Zahtev korisnika ${name} je ${action === 'approve' ? 'odobren' : 'odbijen'}.`)
    return null
  }

  return (
    <section>
      <h1>Zahtevi za autora</h1>

      <div className="field user-filter">
        <label htmlFor="status">Status</label>
        <select
          id="status"
          value={status}
          onChange={(event) => {
            setStatus(event.target.value)
            setMessage('')
          }}
        >
          {Object.entries(REQUEST_STATUSES).map(([value, label]) => (
            <option key={value} value={value}>{label}</option>
          ))}
        </select>
      </div>

      {error && <p className="alert alert-error" role="alert">{error}</p>}
      {message && <p className="alert alert-success" role="status">{message}</p>}

      {loading && <p className="muted">Učitavanje...</p>}
      {!loading && !error && requests.length === 0 && (
        <p className="muted">
          {status === 'pending' ? 'Nema zahteva na čekanju.' : 'Nema zahteva sa ovim statusom.'}
        </p>
      )}
      {!loading && requests.length > 0 && (
        <ul className="request-list">
          {requests.map((request) => (
            <RequestItem key={request.id} request={request} onDecide={decide} />
          ))}
        </ul>
      )}
    </section>
  )
}

function RequestItem({ request, onDecide }) {
  const [rejecting, setRejecting] = useState(false)
  const [reason, setReason] = useState('')
  const [reasonError, setReasonError] = useState(null)
  const [submitting, setSubmitting] = useState(false)
  const { user } = request
  const reasonId = `reason-${request.id}` // na stranici može biti više ovakvih formi

  async function send(action, body) {
    setSubmitting(true)
    setReasonError(await onDecide(request, action, body))
    setSubmitting(false)
  }

  function handleReject(event) {
    event.preventDefault()
    const message = required(reason)
    if (message) {
      setReasonError(message)
      return
    }
    send('reject', { reason: reason.trim() })
  }

  return (
    <li className="card request-item">
      <div className="user-name">
        <Avatar user={user} />
        <div>
          <strong>{user.first_name} {user.last_name}</strong>
          <div className="muted">{user.email}</div>
        </div>
      </div>
      <p className="muted">
        Poslat: {formatDateTime(request.created_at)}
        {request.decided_at && ` · Rešen: ${formatDateTime(request.decided_at)}`}
      </p>
      {request.rejection_reason && <p>Razlog odbijanja: {request.rejection_reason}</p>}

      {request.status === 'pending' && !rejecting && (
        <div className="button-row">
          <button type="button" disabled={submitting} onClick={() => send('approve')}>
            {submitting ? 'Čuvanje...' : 'Odobri'}
          </button>
          <button
            type="button"
            className="btn-danger"
            disabled={submitting}
            onClick={() => setRejecting(true)}
          >
            Odbij
          </button>
        </div>
      )}

      {rejecting && (
        <form className="form" onSubmit={handleReject} noValidate>
          <FormField id={reasonId} label="Razlog odbijanja" error={reasonError}>
            <textarea
              id={reasonId}
              rows={3}
              maxLength={500}
              autoFocus
              value={reason}
              onChange={(event) => {
                setReason(event.target.value)
                setReasonError(null)
              }}
              aria-invalid={Boolean(reasonError)}
              aria-describedby={reasonError ? `${reasonId}-error` : undefined}
            />
          </FormField>
          <div className="button-row">
            <button type="submit" className="btn-danger" disabled={submitting}>
              {submitting ? 'Slanje...' : 'Odbij zahtev'}
            </button>
            <button
              type="button"
              className="btn-secondary"
              disabled={submitting}
              onClick={() => {
                setRejecting(false)
                setReasonError(null)
              }}
            >
              Otkaži
            </button>
          </div>
        </form>
      )}
    </li>
  )
}
