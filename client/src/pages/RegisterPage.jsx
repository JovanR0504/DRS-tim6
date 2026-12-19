import { useState } from 'react'
import { Link, Navigate, useNavigate } from 'react-router-dom'
import { api, ApiError } from '../api/client.js'
import { useAuth } from '../auth/AuthContext.js'
import FormField from '../components/FormField.jsx'
import './AuthPages.css'
import {
  collectErrors,
  email,
  maxLength,
  password,
  pastDate,
  required,
} from '../utils/validation.js'

// Registracija (POST /api/auth/register). Nov korisnik je uvek ribolovac.
// Posle uspešne registracije korisnik se odmah prijavljuje istim podacima.

const GENDERS = [
  { value: 'male', label: 'Muški' },
  { value: 'female', label: 'Ženski' },
  { value: 'other', label: 'Drugo' },
]

// Tekstualna polja i najveća dužina – isto kao RegisterSchema na serveru.
const TEXT_FIELDS = [
  { name: 'first_name', label: 'Ime', max: 50, autoComplete: 'given-name' },
  { name: 'last_name', label: 'Prezime', max: 50, autoComplete: 'family-name' },
  { name: 'country', label: 'Država', max: 60, autoComplete: 'country-name' },
  { name: 'street', label: 'Ulica', max: 100, autoComplete: 'address-line1' },
  { name: 'street_number', label: 'Broj', max: 10, autoComplete: 'off' },
]

const EMPTY_FORM = {
  first_name: '',
  last_name: '',
  email: '',
  password: '',
  password_confirm: '',
  date_of_birth: '',
  gender: '',
  country: '',
  street: '',
  street_number: '',
}

// Današnji datum (lokalni) kao "YYYY-MM-DD", za max na izboru datuma.
function today() {
  const now = new Date()
  const month = String(now.getMonth() + 1).padStart(2, '0')
  const day = String(now.getDate()).padStart(2, '0')
  return `${now.getFullYear()}-${month}-${day}`
}

// Redosled polja na formi: posle greške kursor ide na prvo pogrešno polje,
// da korisnik vidi grešku i kada je ona van ekrana (forma je duga).
const FIELD_ORDER = [
  'first_name',
  'last_name',
  'email',
  'password',
  'password_confirm',
  'date_of_birth',
  'gender',
  'country',
  'street',
  'street_number',
]

function focusFirstError(errors) {
  const first = FIELD_ORDER.find((name) => errors[name])
  if (first) document.getElementById(first)?.focus()
}

function validate(form) {
  const checks = {
    email: email(form.email),
    password: password(form.password),
    // Potvrda lozinke postoji samo na klijentu; server je ne dobija.
    password_confirm:
      form.password_confirm === form.password ? null : 'Lozinke se ne poklapaju.',
    date_of_birth: pastDate(form.date_of_birth),
    gender: form.gender ? null : 'Izaberite pol.',
  }
  for (const field of TEXT_FIELDS) {
    checks[field.name] = required(form[field.name]) || maxLength(form[field.name], field.max)
  }
  return collectErrors(checks)
}

export default function RegisterPage() {
  const { user, login } = useAuth()
  const navigate = useNavigate()

  const [form, setForm] = useState(EMPTY_FORM)
  const [errors, setErrors] = useState({})
  const [serverError, setServerError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  if (user) return <Navigate to="/" replace />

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
      focusFirstError(found)
      return
    }

    // Serveru šaljemo sva polja osim potvrde lozinke (nepoznato polje bi bilo 400).
    const data = { ...form }
    delete data.password_confirm

    setSubmitting(true)
    try {
      await api.post('/api/auth/register', data)
    } catch (err) {
      if (!(err instanceof ApiError)) throw err
      // 409: email je zauzet – prikazujemo ga ispod polja za email.
      const serverErrors = err.status === 409 ? { email: err.message } : err.fields
      if (err.status !== 409) setServerError(err.message)
      setErrors(serverErrors)
      focusFirstError(serverErrors)
      setSubmitting(false)
      return
    }

    try {
      await login(data.email.trim(), data.password)
      navigate('/', { replace: true })
    } catch {
      // Nalog je napravljen, ali prijava nije uspela (npr. server je u međuvremenu
      // pao): šaljemo korisnika na prijavu sa već upisanim emailom.
      navigate('/login', { replace: true, state: { email: data.email.trim() } })
    }
  }

  // Zajednička podešavanja za svaki input: vrednost, promena i greška.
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

  return (
    <section className="auth-page">
      <h1>Registracija</h1>

      <form className="form card" onSubmit={handleSubmit} noValidate>
        {serverError && (
          <div className="alert alert-error" role="alert">
            {serverError}
          </div>
        )}

        {TEXT_FIELDS.slice(0, 2).map((field) => (
          <FormField key={field.name} id={field.name} label={field.label} error={errors[field.name]}>
            <input type="text" autoComplete={field.autoComplete} {...inputProps(field.name)} />
          </FormField>
        ))}

        <FormField id="email" label="Email" error={errors.email}>
          <input type="email" autoComplete="email" {...inputProps('email')} />
        </FormField>

        <FormField id="password" label="Lozinka" error={errors.password}>
          <input type="password" autoComplete="new-password" {...inputProps('password')} />
        </FormField>
        <p className="muted hint">Najmanje 8 karaktera, bar jedno slovo i bar jedna cifra.</p>

        <FormField id="password_confirm" label="Ponovi lozinku" error={errors.password_confirm}>
          <input type="password" autoComplete="new-password" {...inputProps('password_confirm')} />
        </FormField>

        <FormField id="date_of_birth" label="Datum rođenja" error={errors.date_of_birth}>
          <input type="date" max={today()} autoComplete="bday" {...inputProps('date_of_birth')} />
        </FormField>

        <FormField id="gender" label="Pol" error={errors.gender}>
          <select {...inputProps('gender')}>
            <option value="">Izaberite...</option>
            {GENDERS.map((gender) => (
              <option key={gender.value} value={gender.value}>
                {gender.label}
              </option>
            ))}
          </select>
        </FormField>

        {TEXT_FIELDS.slice(2).map((field) => (
          <FormField key={field.name} id={field.name} label={field.label} error={errors[field.name]}>
            <input type="text" autoComplete={field.autoComplete} {...inputProps(field.name)} />
          </FormField>
        ))}

        <button type="submit" disabled={submitting}>
          {submitting ? 'Registracija...' : 'Registruj se'}
        </button>

        <p className="muted">
          Već imaš nalog? <Link to="/login">Prijavi se</Link>
        </p>
      </form>
    </section>
  )
}
