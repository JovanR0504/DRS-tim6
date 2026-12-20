import { useEffect, useState } from 'react'
import { api, ApiError } from '../api/client.js'
import { ROLES, ROLE_LABELS } from '../auth/roles.js'
import Avatar from '../users/Avatar.jsx'
import { formatDateTime } from '../utils/dates.js'
import './UserPages.css'

// Admin: lista svih korisnika, filter po ulozi i brisanje naloga (docs/admin-api.md).
export default function AdminUsersPage() {
  const [role, setRole] = useState('')
  const [users, setUsers] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const [deletingId, setDeletingId] = useState(null)

  useEffect(() => {
    // Ako admin brzo promeni filter, odgovor starog zahteva se zanemaruje.
    let ignore = false
    async function load() {
      setLoading(true)
      setError('')
      try {
        const data = await api.get(`/api/admin/users${role ? `?role=${role}` : ''}`)
        if (!ignore) setUsers(data.users)
      } catch (err) {
        if (!(err instanceof ApiError)) throw err
        if (!ignore) {
          setUsers([])
          setError(err.message)
        }
      }
      if (!ignore) setLoading(false)
    }
    load()
    return () => {
      ignore = true
    }
  }, [role])

  async function handleDelete(user) {
    const name = `${user.first_name} ${user.last_name}`
    // Baza uz nalog briše i sve što je korisnik napravio (ON DELETE CASCADE).
    const question =
      `Obrisati nalog "${name}" (${user.email})?\n` +
      'Brišu se i njegove lokacije, ocene i komentari. Ovo se ne može poništiti.'
    if (!window.confirm(question)) return

    setError('')
    setMessage('')
    setDeletingId(user.id)
    try {
      await api.delete(`/api/admin/users/${user.id}`)
      setUsers((current) => current.filter((u) => u.id !== user.id))
      setMessage(`Nalog "${name}" je obrisan.`)
    } catch (err) {
      if (!(err instanceof ApiError)) throw err
      setError(err.message)
      // 404: drugi admin ga je već obrisao, pa ga sklanjamo i iz naše liste
      if (err.status === 404) setUsers((current) => current.filter((u) => u.id !== user.id))
    }
    setDeletingId(null)
  }

  return (
    <section>
      <h1>Korisnici{!loading && !error && ` (${users.length})`}</h1>

      <div className="field user-filter">
        <label htmlFor="role">Uloga</label>
        <select
          id="role"
          value={role}
          onChange={(event) => {
            setRole(event.target.value)
            setMessage('')
          }}
        >
          <option value="">Sve</option>
          {Object.entries(ROLE_LABELS).map(([value, label]) => (
            <option key={value} value={value}>{label}</option>
          ))}
        </select>
      </div>

      {error && <p className="alert alert-error" role="alert">{error}</p>}
      {message && <p className="alert alert-success" role="status">{message}</p>}

      {loading && <p className="muted">Učitavanje...</p>}
      {!loading && !error && users.length === 0 && <p className="muted">Nema korisnika.</p>}
      {!loading && users.length > 0 && (
        <div className="card table-wrapper">
          <table className="user-table">
            <thead>
              <tr>
                <th>Korisnik</th>
                <th>Email</th>
                <th>Uloga</th>
                <th>Registrovan</th>
                <th>Akcije</th>
              </tr>
            </thead>
            <tbody>
              {users.map((user) => (
                <tr key={user.id}>
                  <td>
                    <div className="user-name">
                      <Avatar user={user} />
                      {user.first_name} {user.last_name}
                    </div>
                  </td>
                  <td>{user.email}</td>
                  <td>{ROLE_LABELS[user.role]}</td>
                  <td>{formatDateTime(user.created_at)}</td>
                  <td>
                    {/* Admin nalog se ne može obrisati; to odbija i Engine (403) */}
                    {user.role !== ROLES.ADMIN && (
                      <button
                        type="button"
                        className="btn-danger"
                        disabled={deletingId !== null}
                        onClick={() => handleDelete(user)}
                      >
                        {deletingId === user.id ? 'Brisanje...' : 'Obriši'}
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  )
}
