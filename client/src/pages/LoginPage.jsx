import { useState } from 'react'
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom'
import { ApiError } from '../api/client.js'
import { useAuth } from '../auth/AuthContext.js'
import FormField from '../components/FormField.jsx'
import { collectErrors, required } from '../utils/validation.js'
import './AuthPages.css'

// Prijava emailom i lozinkom (POST /api/auth/login preko useAuth().login).
// Server vraća: 401 pogrešan email ili lozinka, 429 nalog privremeno blokiran
// posle 3 promašaja (poruka sadrži koliko je minuta ostalo), 400 neispravan unos.
export default function LoginPage() {
  const { user, login } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()

  // Registracija nas šalje ovde sa emailom ako automatska prijava nije uspela.
  const [form, setForm] = useState({ email: location.state?.email || '', password: '' })
  const [errors, setErrors] = useState({})
  const [serverError, setServerError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  // Stranica sa koje je ProtectedRoute poslao korisnika na prijavu, inače početna.
  const redirectTo = location.state?.from || '/'

  // Prijavljen korisnik nema šta da traži ovde. Ovo radi i odmah posle uspešne
  // prijave (user se postavi), pa oba puta idemo na isto mesto.
  if (user) return <Navigate to={redirectTo} replace />

  function handleChange(event) {
    const { name, value } = event.target
    setForm((current) => ({ ...current, [name]: value }))
    // Greška polja nestaje čim korisnik počne da ga ispravlja.
    setErrors((current) => ({ ...current, [name]: null }))
  }

  async function handleSubmit(event) {
    event.preventDefault()
    setServerError('')

    // Isto kao LoginSchema na serveru: samo da polja nisu prazna. Format emaila
    // se ne proverava, jer pogrešan email je samo neuspešna prijava.
    const found = collectErrors({ email: required(form.email), password: required(form.password) })
    if (Object.keys(found).length) {
      setErrors(found)
      return
    }

    setSubmitting(true)
    try {
      // Lozinka se šalje tačno kako je uneta (razmak može biti deo lozinke).
      await login(form.email.trim(), form.password)
      navigate(redirectTo, { replace: true })
    } catch (err) {
      if (!(err instanceof ApiError)) throw err
      // 401 i 429 imaju poruku za korisnika sa servera; 0 = server nije dostupan.
      setServerError(err.message)
      setErrors(err.fields)
      // Posle neuspešne prijave lozinka se briše, email ostaje.
      setForm((current) => ({ ...current, password: '' }))
      setSubmitting(false)
    }
  }

  return (
    <section className="auth-page">
      <h1>Prijava</h1>

      <form className="form card" onSubmit={handleSubmit} noValidate>
        {serverError && (
          <div className="alert alert-error" role="alert">
            {serverError}
          </div>
        )}

        <FormField id="email" label="Email" error={errors.email}>
          <input
            id="email"
            name="email"
            type="email"
            autoComplete="email"
            autoFocus
            value={form.email}
            onChange={handleChange}
            aria-invalid={Boolean(errors.email)}
            aria-describedby={errors.email ? 'email-error' : undefined}
          />
        </FormField>

        <FormField id="password" label="Lozinka" error={errors.password}>
          <input
            id="password"
            name="password"
            type="password"
            autoComplete="current-password"
            value={form.password}
            onChange={handleChange}
            aria-invalid={Boolean(errors.password)}
            aria-describedby={errors.password ? 'password-error' : undefined}
          />
        </FormField>

        <button type="submit" disabled={submitting}>
          {submitting ? 'Prijavljivanje...' : 'Prijavi se'}
        </button>

        <p className="muted">
          Nemaš nalog? <Link to="/register">Registruj se</Link>
        </p>
      </form>
    </section>
  )
}
