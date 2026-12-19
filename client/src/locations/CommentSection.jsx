import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, ApiError } from '../api/client.js'
import { useAuth } from '../auth/AuthContext.js'
import { ROLES } from '../auth/roles.js'
import FormField from '../components/FormField.jsx'
import { collectErrors, maxLength, required } from '../utils/validation.js'

// Pravila su ista kao CommentInputSchema na serveru
function validate(form) {
  return collectErrors({
    title: required(form.title) || maxLength(form.title, 100),
    text: required(form.text) || maxLength(form.text, 2000),
  })
}

function formatDate(value) {
  // Engine šalje UTC bez oznake zone ("2026-12-19T14:00:00"), pa dodajemo "Z"
  return new Date(`${value}Z`).toLocaleString('sr-Latn-RS', {
    dateStyle: 'medium',
    timeStyle: 'short',
  })
}

// Komentari na lokaciju: lista (javna), forma za nov komentar (prijavljeni),
// izmena i brisanje sopstvenog komentara; admin može da obriše bilo koji.
export default function CommentSection({ locationId }) {
  const { user } = useAuth()
  const [comments, setComments] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let ignore = false
    api
      .get(`/api/locations/${locationId}/comments`)
      .then((data) => !ignore && setComments(data.comments))
      .catch((err) => {
        if (!(err instanceof ApiError)) throw err
        if (!ignore) setError(err.message)
      })
      .finally(() => !ignore && setLoading(false))
    return () => {
      ignore = true
    }
  }, [locationId])

  function replaceComment(updated) {
    setComments((current) => current.map((c) => (c.id === updated.id ? updated : c)))
  }

  async function handleDelete(comment) {
    if (!window.confirm(`Obrisati komentar "${comment.title}"?`)) return
    try {
      await api.delete(`/api/comments/${comment.id}`)
      setComments((current) => current.filter((c) => c.id !== comment.id))
    } catch (err) {
      if (!(err instanceof ApiError)) throw err
      setError(err.message)
    }
  }

  return (
    <section className="comments">
      <h2>Komentari ({comments.length})</h2>

      {user ? (
        <CommentForm
          submitLabel="Objavi komentar"
          onSubmit={async (form) => {
            const data = await api.post(`/api/locations/${locationId}/comments`, form)
            setComments((current) => [data.comment, ...current]) // najnoviji prvi
          }}
        />
      ) : (
        <p className="muted">
          <Link to="/login" state={{ from: `/locations/${locationId}` }}>Prijavite se</Link> da biste
          ostavili komentar.
        </p>
      )}

      {error && <div className="alert alert-error" role="alert">{error}</div>}

      {loading ? (
        <p className="muted">Učitavanje komentara...</p>
      ) : comments.length === 0 ? (
        <p className="muted">Još nema komentara.</p>
      ) : (
        <ul className="comment-list">
          {comments.map((comment) => (
            <CommentItem
              key={comment.id}
              comment={comment}
              canEdit={user?.id === comment.user.id}
              canDelete={user?.id === comment.user.id || user?.role === ROLES.ADMIN}
              onUpdated={replaceComment}
              onDelete={() => handleDelete(comment)}
            />
          ))}
        </ul>
      )}
    </section>
  )
}

function CommentItem({ comment, canEdit, canDelete, onUpdated, onDelete }) {
  const [editing, setEditing] = useState(false)

  if (editing) {
    return (
      <li className="card">
        <CommentForm
          initial={{ title: comment.title, text: comment.text }}
          submitLabel="Sačuvaj"
          onCancel={() => setEditing(false)}
          onSubmit={async (form) => {
            const data = await api.patch(`/api/comments/${comment.id}`, form)
            onUpdated(data.comment)
            setEditing(false)
          }}
        />
      </li>
    )
  }

  return (
    <li className="card comment">
      <div className="comment-header">
        <strong>{comment.title}</strong>
        <span className="muted small">
          {comment.user.first_name} {comment.user.last_name} · {formatDate(comment.created_at)}
          {comment.updated_at !== comment.created_at && ' (izmenjeno)'}
        </span>
      </div>
      <p className="comment-text">{comment.text}</p>
      {(canEdit || canDelete) && (
        <div className="comment-actions">
          {canEdit && (
            <button type="button" className="link-button" onClick={() => setEditing(true)}>
              Izmeni
            </button>
          )}
          {canDelete && (
            <button type="button" className="link-button danger" onClick={onDelete}>
              Obriši
            </button>
          )}
        </div>
      )}
    </li>
  )
}

// Forma za nov komentar i za izmenu. onSubmit šalje zahtev; greške servera prikazuje forma.
function CommentForm({ initial = { title: '', text: '' }, submitLabel, onSubmit, onCancel }) {
  const [form, setForm] = useState(initial)
  const [errors, setErrors] = useState({})
  const [serverError, setServerError] = useState('')
  const [submitting, setSubmitting] = useState(false)
  // Jedinstveni id-jevi polja, jer na stranici može biti više formi (nova + izmena)
  const [prefix] = useState(() => `comment-${Math.random().toString(36).slice(2, 8)}`)

  function handleChange(event) {
    const { name, value } = event.target
    setForm((current) => ({ ...current, [name]: value }))
    setErrors((current) => ({ ...current, [name]: null }))
  }

  async function handleSubmit(event) {
    event.preventDefault()
    setServerError('')
    const found = validate(form)
    if (Object.keys(found).length) {
      setErrors(found)
      return
    }
    setSubmitting(true)
    try {
      await onSubmit({ title: form.title.trim(), text: form.text.trim() })
      if (!onCancel) setForm({ title: '', text: '' }) // nova forma se prazni posle objave
    } catch (err) {
      if (!(err instanceof ApiError)) throw err
      setServerError(err.message)
      setErrors(err.fields)
    }
    setSubmitting(false)
  }

  return (
    <form className="form comment-form" onSubmit={handleSubmit} noValidate>
      {serverError && <div className="alert alert-error" role="alert">{serverError}</div>}
      <FormField id={`${prefix}-title`} label="Naslov" error={errors.title}>
        <input
          id={`${prefix}-title`}
          name="title"
          value={form.title}
          onChange={handleChange}
          maxLength={100}
          aria-invalid={Boolean(errors.title)}
        />
      </FormField>
      <FormField id={`${prefix}-text`} label="Komentar" error={errors.text}>
        <textarea
          id={`${prefix}-text`}
          name="text"
          rows={3}
          value={form.text}
          onChange={handleChange}
          maxLength={2000}
          aria-invalid={Boolean(errors.text)}
        />
      </FormField>
      <div className="actions">
        <button type="submit" disabled={submitting}>
          {submitting ? 'Slanje...' : submitLabel}
        </button>
        {onCancel && (
          <button type="button" className="btn-secondary" onClick={onCancel}>
            Otkaži
          </button>
        )}
      </div>
    </form>
  )
}
