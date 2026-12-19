import { useEffect, useState } from 'react'
import { Link, useLocation, useNavigate, useParams } from 'react-router-dom'
import { api, ApiError } from '../api/client.js'
import { useAuth } from '../auth/AuthContext.js'
import FormField from '../components/FormField.jsx'
import { imageUrl } from '../config.js'
import { DIFFICULTIES, TAGS, WATER_TYPES } from '../locations/labels.js'
import {
  EMPTY_FORM,
  MAX_FISH,
  TEXT_FIELDS,
  checkImage,
  formFromLocation,
  serverFieldErrors,
  toPayload,
  validate,
} from '../locations/locationForm.js'
import './LocationPages.css'

// Redosled polja na formi: posle greške kursor ide na prvo pogrešno polje.
const FIELD_ORDER = ['name', 'latitude', 'longitude', 'water_type', 'fish', 'season',
  'time_of_day', 'trip_duration', 'difficulty', 'recommended_anglers', 'equipment',
  'technique', 'image']

function focusFirstError(errors) {
  const first = FIELD_ORDER.find((name) => errors[name])
  if (first) document.getElementById(first)?.focus()
}

// Nova lokacija (/locations/new) i izmena (/locations/:id/edit) – ista forma.
// Ruta je dostupna samo autoru (App.jsx); izmenu tuđe lokacije odbija i Engine (403).
// Slika se šalje posebnim zahtevom, posle čuvanja podataka (docs/lokacije-api.md).
export default function LocationFormPage() {
  const { id } = useParams()
  const isEdit = Boolean(id)
  const { user } = useAuth()
  const navigate = useNavigate()
  const routerLocation = useLocation()

  const [form, setForm] = useState(EMPTY_FORM)
  const [location, setLocation] = useState(null) // postojeća lokacija (izmena)
  const [imageFile, setImageFile] = useState(null)
  const [removeImage, setRemoveImage] = useState(false)
  const [errors, setErrors] = useState({})
  // Poruka može stići sa nove lokacije, ako slika tamo nije prošla.
  const [serverError, setServerError] = useState(routerLocation.state?.message || '')
  const [loading, setLoading] = useState(isEdit)
  const [submitting, setSubmitting] = useState(false)

  // Izmena: učitaj postojeće podatke u formu
  useEffect(() => {
    if (!isEdit) return
    let ignore = false
    api
      .get(`/api/locations/${id}`)
      .then((data) => {
        if (ignore) return
        setLocation(data.location)
        setForm(formFromLocation(data.location))
      })
      .catch((err) => {
        if (!(err instanceof ApiError)) throw err
        if (!ignore) setServerError(err.status === 404 ? 'Lokacija ne postoji.' : err.message)
      })
      .finally(() => !ignore && setLoading(false))
    return () => {
      ignore = true
    }
  }, [id, isEdit])

  // Prikaz izabrane slike pre slanja (privremena adresa u pregledaču).
  // Stara adresa se oslobađa kada se izabere druga slika ili napusti stranica.
  const [preview, setPreview] = useState(null)
  useEffect(() => () => preview && URL.revokeObjectURL(preview), [preview])

  function handleChange(event) {
    const { name, type, value, checked } = event.target
    setForm((current) => ({ ...current, [name]: type === 'checkbox' ? checked : value }))
    setErrors((current) => ({ ...current, [name]: null }))
  }

  function handleImage(event) {
    const file = event.target.files[0] || null
    const message = checkImage(file)
    setErrors((current) => ({ ...current, image: message }))
    const ok = file && !message
    setImageFile(ok ? file : null)
    setPreview(ok ? URL.createObjectURL(file) : null)
    if (ok) setRemoveImage(false)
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

    setSubmitting(true)
    let saved
    try {
      const payload = toPayload(form)
      const data = isEdit
        ? await api.patch(`/api/locations/${id}`, payload)
        : await api.post('/api/locations', payload)
      saved = data.location
    } catch (err) {
      if (!(err instanceof ApiError)) throw err
      const fieldErrors = serverFieldErrors(err.fields)
      setServerError(err.message)
      setErrors(fieldErrors)
      focusFirstError(fieldErrors)
      setSubmitting(false)
      return
    }

    // Podaci su sačuvani; sada slika (ako je izabrana ili treba da se ukloni).
    try {
      if (imageFile) {
        const formData = new FormData()
        formData.append('image', imageFile)
        await api.put(`/api/locations/${saved.id}/image`, formData)
      } else if (removeImage && saved.image) {
        await api.delete(`/api/locations/${saved.id}/image`)
      }
    } catch (err) {
      if (!(err instanceof ApiError)) throw err
      // Lokacija postoji, samo slika nije prošla: nastavljamo kao izmena te lokacije.
      const message = `Podaci su sačuvani, ali slika nije: ${err.message}`
      if (!isEdit) {
        navigate(`/locations/${saved.id}/edit`, { replace: true, state: { message } })
        return
      }
      setServerError(message)
      setErrors({ image: err.message })
      setSubmitting(false)
      return
    }

    navigate(`/locations/${saved.id}`)
  }

  if (loading) return <p className="muted">Učitavanje...</p>
  if (isEdit && !location) {
    return (
      <section>
        <div className="alert alert-error" role="alert">{serverError}</div>
        <p><Link to="/locations">← Nazad na lokacije</Link></p>
      </section>
    )
  }
  if (isEdit && location.author.id !== user.id) {
    return (
      <section>
        <div className="alert alert-error" role="alert">
          Samo autor lokacije može da je menja.
        </div>
        <p><Link to={`/locations/${id}`}>← Nazad na lokaciju</Link></p>
      </section>
    )
  }

  // Zajednička svojstva za input: id, name, vrednost, greška
  const field = (name) => ({
    id: name,
    name,
    value: form[name],
    onChange: handleChange,
    'aria-invalid': Boolean(errors[name]),
    'aria-describedby': errors[name] ? `${name}-error` : undefined,
  })

  const currentImage = preview || (!removeImage && location?.image ? imageUrl(location.image) : null)

  return (
    <section className="location-form-page">
      <p>
        <Link to={isEdit ? `/locations/${id}` : '/locations'}>← Nazad</Link>
      </p>
      <h1>{isEdit ? 'Izmena lokacije' : 'Nova lokacija'}</h1>

      <form className="form card location-form" onSubmit={handleSubmit} noValidate>
        {serverError && <div className="alert alert-error" role="alert">{serverError}</div>}

        <FormField id="name" label="Naziv lokacije" error={errors.name}>
          <input {...field('name')} maxLength={120} placeholder="npr. Dunav kod Banatske Palanke" />
        </FormField>

        <div className="form-row">
          <FormField id="latitude" label="Geografska širina (−90 do 90)" error={errors.latitude}>
            <input {...field('latitude')} type="number" step="any" min={-90} max={90} />
          </FormField>
          <FormField id="longitude" label="Geografska dužina (−180 do 180)" error={errors.longitude}>
            <input {...field('longitude')} type="number" step="any" min={-180} max={180} />
          </FormField>
        </div>

        <div className="form-row">
          <FormField id="water_type" label="Tip vode" error={errors.water_type}>
            <select {...field('water_type')}>
              <option value="">Izaberite...</option>
              {Object.entries(WATER_TYPES).map(([value, label]) => (
                <option key={value} value={value}>{label}</option>
              ))}
            </select>
          </FormField>
          <FormField id="difficulty" label="Težina ribolova" error={errors.difficulty}>
            <select {...field('difficulty')}>
              <option value="">Izaberite...</option>
              {Object.entries(DIFFICULTIES).map(([value, label]) => (
                <option key={value} value={value}>{label}</option>
              ))}
            </select>
          </FormField>
        </div>

        <FormField id="fish" label={`Ciljne ribe (odvojene zarezom, najviše ${MAX_FISH})`} error={errors.fish}>
          <input {...field('fish')} placeholder="npr. šaran, smuđ, som" />
        </FormField>

        <div className="form-row">
          {TEXT_FIELDS.map(({ name, label, max, placeholder }) => (
            <FormField key={name} id={name} label={label} error={errors[name]}>
              <input {...field(name)} maxLength={max} placeholder={placeholder} />
            </FormField>
          ))}
        </div>

        <FormField id="recommended_anglers" label="Preporučen broj ribolovaca" error={errors.recommended_anglers}>
          <input {...field('recommended_anglers')} type="number" min={1} max={50} step={1} />
        </FormField>

        <FormField id="equipment" label="Oprema i mamci" error={errors.equipment}>
          <textarea {...field('equipment')} rows={3} maxLength={2000} />
        </FormField>

        <FormField id="technique" label="Koraci / tehnika ribolova" error={errors.technique}>
          <textarea {...field('technique')} rows={4} maxLength={2000} />
        </FormField>

        <fieldset className="checkboxes">
          <legend>Dodatne oznake</legend>
          {Object.entries(TAGS).map(([name, label]) => (
            <label key={name}>
              <input type="checkbox" name={name} checked={form[name]} onChange={handleChange} />
              {label}
            </label>
          ))}
        </fieldset>

        <FormField id="image" label="Slika lokacije (JPG, PNG ili WEBP, do 2 MB)" error={errors.image}>
          <input id="image" type="file" accept="image/jpeg,image/png,image/webp" onChange={handleImage} />
        </FormField>
        {currentImage && (
          <div className="image-preview">
            <img src={currentImage} alt="Izabrana slika" />
            {isEdit && location.image && !imageFile && (
              <button type="button" className="link-button danger" onClick={() => setRemoveImage(true)}>
                Ukloni sliku
              </button>
            )}
          </div>
        )}
        {removeImage && <p className="muted small">Slika će biti uklonjena kada sačuvate.</p>}

        <div className="actions">
          <button type="submit" disabled={submitting}>
            {submitting ? 'Čuvanje...' : isEdit ? 'Sačuvaj izmene' : 'Objavi lokaciju'}
          </button>
          <Link to={isEdit ? `/locations/${id}` : '/locations'}>Otkaži</Link>
        </div>
      </form>
    </section>
  )
}
