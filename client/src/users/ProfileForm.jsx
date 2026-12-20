import { useState } from 'react'
import { api, ApiError } from '../api/client.js'
import { useAuth } from '../auth/AuthContext.js'
import FormField from '../components/FormField.jsx'
import { today } from '../utils/dates.js'
import { collectErrors } from '../utils/validation.js'
import {
  ADDRESS_FIELDS,
  GENDERS,
  NAME_FIELDS,
  checkUserFields,
  focusFirstError,
} from './userFields.js'

// Polja profila po redosledu na formi
const FIELDS = ['first_name', 'last_name', 'email', 'date_of_birth', 'gender', 'country', 'street',
  'street_number']
const FIELD_ORDER = [...FIELDS, 'current_password']

function formFromUser(user) {
  return {
    ...Object.fromEntries(FIELDS.map((name) => [name, user[name] ?? ''])),
    current_password: '',
  }
}

// Samo polja koja su zaista promenjena (PATCH). Server email čuva malim slovima,
// pa razlika samo u veličini slova nije promena.
function changedFields(form, user) {
  const changes = {}
  for (const name of FIELDS) {
    let value = form[name].trim()
    if (name === 'email') value = value.toLowerCase()
    if (value !== (user[name] ?? '')) changes[name] = value
  }
  return changes
}

// Izmena podataka profila (PATCH /api/users/me).
export default function ProfileForm() {
  const { user, setUser } = useAuth()
  const [form, setForm] = useState(() => formFromUser(user))
  const [errors, setErrors] = useState({})
  const [serverError, setServerError] = useState('')
  const [message, setMessage] = useState('')
  const [submitting, setSubmitting] = useState(false)

  const changes = changedFields(form, user)
  // Promena emaila menja i način prijave, pa server traži potvrdu lozinkom.
  const emailChanged = 'email' in changes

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
      ...checkUserFields(form),
      current_password: emailChanged && !form.current_password ? 'Unesite trenutnu lozinku.' : null,
    })
    setErrors(found)
    if (Object.keys(found).length) {
      focusFirstError(found, FIELD_ORDER)
      return
    }
    if (!Object.keys(changes).length) {
      setMessage('Nema izmena za čuvanje.')
      return
    }

    const body = emailChanged ? { ...changes, current_password: form.current_password } : changes
    setSubmitting(true)
    try {
      const data = await api.patch('/api/users/me', body)
      setUser(data.user) // odmah menja i ime u navigaciji
      setForm(formFromUser(data.user))
      setMessage('Podaci su sačuvani.')
    } catch (err) {
      if (!(err instanceof ApiError)) throw err
      setErrors(err.fields)
      // Ako je greška već ispisana kod polja, ne ponavljamo je na vrhu forme.
      if (!Object.keys(err.fields).length) setServerError(err.message)
      focusFirstError(err.fields, FIELD_ORDER)
    }
    setSubmitting(false)
  }

  function inputProps(name) {
    return {
      id: name,
      name,
      value: form[name],
      onChange: handleChange,
      'aria-invalid': Boolean(errors[name]),
      'aria-describedby': errors[name] ? `${name}-error` : undefined,
    }
  }

  function textField(field) {
    return (
      <FormField key={field.name} id={field.name} label={field.label} error={errors[field.name]}>
        <input type="text" autoComplete={field.autoComplete} {...inputProps(field.name)} />
      </FormField>
    )
  }

  return (
    <form className="form card" onSubmit={handleSubmit} noValidate>
      <h2>Lični podaci</h2>
      {serverError && <p className="alert alert-error" role="alert">{serverError}</p>}

      {NAME_FIELDS.map(textField)}

      <FormField id="email" label="Email" error={errors.email}>
        <input type="email" autoComplete="email" {...inputProps('email')} />
      </FormField>
      {emailChanged && (
        <FormField
          id="current_password"
          label="Trenutna lozinka (potrebna za promenu emaila)"
          error={errors.current_password}
        >
          <input
            type="password"
            autoComplete="current-password"
            {...inputProps('current_password')}
          />
        </FormField>
      )}

      <FormField id="date_of_birth" label="Datum rođenja" error={errors.date_of_birth}>
        <input type="date" max={today()} autoComplete="bday" {...inputProps('date_of_birth')} />
      </FormField>

      <FormField id="gender" label="Pol" error={errors.gender}>
        <select {...inputProps('gender')}>
          <option value="">Izaberite...</option>
          {GENDERS.map((gender) => (
            <option key={gender.value} value={gender.value}>{gender.label}</option>
          ))}
        </select>
      </FormField>

      {ADDRESS_FIELDS.map(textField)}

      {message && <p className="alert alert-success" role="status">{message}</p>}
      <button type="submit" disabled={submitting}>
        {submitting ? 'Čuvanje...' : 'Sačuvaj izmene'}
      </button>
    </form>
  )
}
