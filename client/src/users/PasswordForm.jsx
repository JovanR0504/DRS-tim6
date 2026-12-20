import { useState } from 'react'
import { api, ApiError } from '../api/client.js'
import FormField from '../components/FormField.jsx'
import { collectErrors, password } from '../utils/validation.js'
import { focusFirstError } from './userFields.js'

const EMPTY_FORM = { current_password: '', new_password: '', confirm_password: '' }

const FIELDS = [
  { name: 'current_password', label: 'Trenutna lozinka', autoComplete: 'current-password' },
  {
    name: 'new_password',
    label: 'Nova lozinka (najmanje 8 karaktera, slovo i cifra)',
    autoComplete: 'new-password',
  },
  { name: 'confirm_password', label: 'Ponovi novu lozinku', autoComplete: 'new-password' },
]

// Na istoj stranici i forma profila ima polje "current_password", a id mora biti jedinstven.
const fieldId = (name) => `password-${name}`

function showFirstError(errors) {
  const withIds = Object.fromEntries(Object.entries(errors).map(([k, v]) => [fieldId(k), v]))
  focusFirstError(withIds, FIELDS.map((field) => fieldId(field.name)))
}

// Promena lozinke (PUT /api/users/me/password).
export default function PasswordForm() {
  const [form, setForm] = useState(EMPTY_FORM)
  const [errors, setErrors] = useState({})
  const [serverError, setServerError] = useState('')
  const [message, setMessage] = useState('')
  const [submitting, setSubmitting] = useState(false)

  function handleChange(event) {
    const { name, value } = event.target
    setForm((current) => ({ ...current, [name]: value }))
    setErrors((current) => ({ ...current, [name]: null }))
    setMessage('')
  }

  async function handleSubmit(event) {
    event.preventDefault()
    setServerError('')
    setMessage('')

    const found = collectErrors({
      current_password: form.current_password ? null : 'Unesite trenutnu lozinku.',
      new_password: password(form.new_password),
      // Potvrda postoji samo na klijentu; server je ne dobija.
      confirm_password:
        form.confirm_password === form.new_password ? null : 'Lozinke se ne poklapaju.',
    })
    setErrors(found)
    if (Object.keys(found).length) {
      showFirstError(found)
      return
    }

    setSubmitting(true)
    try {
      await api.put('/api/users/me/password', {
        current_password: form.current_password,
        new_password: form.new_password,
      })
      setForm(EMPTY_FORM)
      setMessage('Lozinka je promenjena.')
    } catch (err) {
      if (!(err instanceof ApiError)) throw err
      setErrors(err.fields)
      if (!Object.keys(err.fields).length) setServerError(err.message)
      showFirstError(err.fields)
    }
    setSubmitting(false)
  }

  return (
    <form className="form card" onSubmit={handleSubmit} noValidate>
      <h2>Promena lozinke</h2>
      {serverError && <p className="alert alert-error" role="alert">{serverError}</p>}

      {FIELDS.map(({ name, label, autoComplete }) => (
        <FormField key={name} id={fieldId(name)} label={label} error={errors[name]}>
          <input
            type="password"
            id={fieldId(name)}
            name={name}
            autoComplete={autoComplete}
            value={form[name]}
            onChange={handleChange}
            aria-invalid={Boolean(errors[name])}
            aria-describedby={errors[name] ? `${fieldId(name)}-error` : undefined}
          />
        </FormField>
      ))}

      {message && <p className="alert alert-success" role="status">{message}</p>}
      <button type="submit" disabled={submitting}>
        {submitting ? 'Čuvanje...' : 'Promeni lozinku'}
      </button>
    </form>
  )
}
